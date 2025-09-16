from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.db.models import Sum, Count, Q, F
from django.utils.translation import gettext_lazy as _
from django.core.paginator import Paginator
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from decimal import Decimal

from .models import Budget, Facture
from sites.models import Site
from users.decorators import role_required


@login_required
def finance_dashboard(request):
    """
    Dashboard financier principal
    """
    # Statistiques globales
    total_budgets = Budget.objects.aggregate(
        total=Sum('montant_total')
    )

    # Statistiques des sites
    sites_stats = Site.objects.aggregate(
        total_budget_sites=Sum('budget_previsionnel'),
        total_facture=Sum('montant_facture'),
        total_paye=Sum('montant_paye')
    )

    # Calculs des taux
    total_budget = total_budgets['total'] or 0
    total_budget_sites = sites_stats['total_budget_sites'] or 0
    total_engage = sites_stats['total_facture'] or 0
    total_realise = sites_stats['total_paye'] or 0

    taux_engagement = (total_engage / total_budget_sites * 100) if total_budget_sites > 0 else 0
    taux_realisation = (total_realise / total_engage * 100) if total_engage > 0 else 0

    # Sites en dépassement budgétaire
    sites_depassement = Site.objects.filter(
        montant_facture__gt=F('budget_previsionnel'),
        budget_previsionnel__isnull=False
    ).select_related('responsable_site')

    # Factures en retard
    factures_retard = Facture.objects.filter(
        date_echeance__lt=timezone.now().date(),
        statut__in=[Facture.StatutFacture.EMISE, Facture.StatutFacture.ENVOYEE]
    ).select_related('site')

    # Factures récentes
    factures_recentes = Facture.objects.select_related('site').order_by('-created_at')[:5]

    # Budgets par statut
    budgets_stats = {
        'valides': Budget.objects.filter(date_validation__isnull=False).count(),
        'brouillons': Budget.objects.filter(date_validation__isnull=True).count(),
        'alertes': Site.objects.filter(
            montant_facture__gt=F('budget_previsionnel') * 0.8,
            budget_previsionnel__isnull=False
        ).count(),
    }

    context = {
        'total_budget': total_budget,
        'total_engage': total_engage,
        'total_realise': total_realise,
        'taux_engagement': round(taux_engagement, 1),
        'taux_realisation': round(taux_realisation, 1),
        'sites_depassement': sites_depassement[:5],
        'factures_retard': factures_retard[:5],
        'factures_recentes': factures_recentes,
        'budgets_stats': budgets_stats,
        'nb_sites_depassement': sites_depassement.count(),
        'nb_factures_retard': factures_retard.count(),
    }

    return render(request, 'finance/dashboard.html', context)


@login_required
def budget_list(request):
    """
    Liste des budgets
    """
    budgets = Budget.objects.select_related('site', 'created_by').order_by('-date_creation')

    # Filtres
    statut = request.GET.get('statut', '')
    site_id = request.GET.get('site', '')

    if statut == 'valide':
        budgets = budgets.filter(date_validation__isnull=False)
    elif statut == 'brouillon':
        budgets = budgets.filter(date_validation__isnull=True)
    elif statut == 'alerte':
        budgets = budgets.filter(
            site__montant_facture__gt=F('montant_total') * 0.8,
            site__budget_previsionnel__isnull=False
        )

    if site_id:
        budgets = budgets.filter(site_id=site_id)

    # Pagination
    paginator = Paginator(budgets, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Sites pour le filtre
    sites = Site.objects.all().order_by('code_site')

    context = {
        'page_obj': page_obj,
        'sites': sites,
        'current_filters': {
            'statut': statut,
            'site': site_id,
        }
    }

    return render(request, 'finance/budget_list.html', context)


@login_required
def budget_detail(request, pk):
    """
    Détail d'un budget
    """
    budget = get_object_or_404(Budget, pk=pk)

    # Factures liées au site
    factures = Facture.objects.filter(site=budget.site).order_by('-date_emission')

    # Historique des paiements
    paiements_stats = factures.aggregate(
        total_facture=Sum('montant_ttc'),
        total_paye=Sum('montant_ttc', filter=Q(statut=Facture.StatutFacture.PAYEE))
    )

    context = {
        'budget': budget,
        'factures': factures[:10],  # 10 dernières factures
        'paiements_stats': paiements_stats,
        'can_edit': request.user.has_perm('finance.change_budget'),
        'can_validate': request.user.role in ['manager', 'superviseur'],
    }

    return render(request, 'finance/budget_detail.html', context)


@login_required
@role_required(['manager', 'superviseur'])
def budget_validate(request, pk):
    """
    Valider un budget
    """
    budget = get_object_or_404(Budget, pk=pk)

    if request.method == 'POST':
        if not budget.is_validated:
            budget.date_validation = timezone.now()
            budget.validated_by = request.user
            budget.save()

            messages.success(request, _('Budget validé avec succès.'))
        else:
            messages.warning(request, _('Ce budget est déjà validé.'))

    return redirect('finance:budget_detail', pk=pk)


@login_required
def facture_list(request):
    """
    Liste moderne des factures avec KPI et filtres avancés
    """
    from datetime import timedelta

    factures = Facture.objects.select_related('site').order_by('-date_emission')

    # Calcul des KPI améliorés
    total_factures = factures.count()
    stats = {
        'total': total_factures,
        'brouillon': factures.filter(statut='brouillon').count(),
        'emise': factures.filter(statut='emise').count(),
        'payee': factures.filter(statut='payee').count(),
        'montant_total': factures.aggregate(total=Sum('montant_ttc'))['total'] or 0,
    }

    # Filtres améliorés
    search = request.GET.get('search', '')
    if search:
        factures = factures.filter(
            Q(numero__icontains=search) |
            Q(site__code_site__icontains=search) |
            Q(site__libelle__icontains=search)
        )

    statut = request.GET.get('statut', '')
    if statut:
        factures = factures.filter(statut=statut)

    type_facture = request.GET.get('type_facture', '')
    if type_facture:
        factures = factures.filter(type_facture=type_facture)

    mois = request.GET.get('mois', '')
    if mois:
        try:
            year, month = mois.split('-')
            factures = factures.filter(
                date_emission__year=int(year),
                date_emission__month=int(month)
            )
        except ValueError:
            pass

    # Pagination avec plus d'éléments par page
    paginator = Paginator(factures, 50)  # 50 factures par page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Données pour les filtres
    statuts = Facture.STATUT_CHOICES
    types = Facture.TYPE_FACTURE_CHOICES

    # Dates pour les calculs d'urgence
    today = timezone.now().date()
    week_from_now = today + timedelta(days=7)

    context = {
        'page_obj': page_obj,
        'stats': stats,
        'statuts': statuts,
        'types': types,
        'today': today,
        'week_from_now': week_from_now,
        'current_filters': {
            'search': search,
            'statut': statut,
            'type_facture': type_facture,
            'mois': mois,
        }
    }

    return render(request, 'finance/facture_list_modern.html', context)


@login_required
def facture_detail(request, pk):
    """
    Détail d'une facture
    """
    facture = get_object_or_404(Facture, pk=pk)

    context = {
        'facture': facture,
        'can_edit': request.user.has_perm('finance.change_facture'),
        'can_mark_paid': request.user.role in ['manager', 'superviseur'],
    }

    return render(request, 'finance/facture_detail.html', context)


@login_required
@role_required(['manager', 'superviseur'])
def facture_mark_paid(request, pk):
    """
    Marquer une facture comme payée
    """
    facture = get_object_or_404(Facture, pk=pk)

    if request.method == 'POST':
        if facture.statut != Facture.StatutFacture.PAYEE:
            facture.statut = Facture.StatutFacture.PAYEE
            facture.date_paiement = timezone.now().date()
            facture.save()

            # Mettre à jour le montant payé du site
            site = facture.site
            site.montant_paye = site.factures.filter(
                statut=Facture.StatutFacture.PAYEE
            ).aggregate(total=Sum('montant_ttc'))['total'] or 0
            site.save(update_fields=['montant_paye'])

            messages.success(request, _('Facture marquée comme payée.'))
        else:
            messages.warning(request, _('Cette facture est déjà payée.'))

    return redirect('finance:facture_detail', pk=pk)


@login_required
def financial_alerts_api(request):
    """
    API pour les alertes financières
    """
    alerts = []

    # Sites en dépassement budgétaire
    sites_depassement = Site.objects.filter(
        montant_facture__gt=F('budget_previsionnel'),
        budget_previsionnel__isnull=False
    ).select_related('responsable_site')

    for site in sites_depassement:
        if site.budget_previsionnel and site.budget_previsionnel > 0:
            depassement = ((site.montant_facture - site.budget_previsionnel) / site.budget_previsionnel) * 100
            alerts.append({
                'type': 'budget_overrun',
                'severity': 'high' if depassement > 20 else 'medium',
                'title': f'Dépassement budgétaire - {site.code_station}',
                'message': f'Dépassement de {depassement:.1f}% ({site.montant_facture - site.budget_previsionnel:,.0f} MAD)',
                'url': site.get_absolute_url(),
                'date': site.updated_at.isoformat(),
            })

    # Factures en retard
    factures_retard = Facture.objects.filter(
        date_echeance__lt=timezone.now().date(),
        statut__in=[Facture.StatutFacture.EMISE, Facture.StatutFacture.ENVOYEE]
    ).select_related('site')

    for facture in factures_retard:
        alerts.append({
            'type': 'payment_overdue',
            'severity': 'high' if facture.jours_retard > 30 else 'medium',
            'title': f'Facture en retard - {facture.numero}',
            'message': f'En retard de {facture.jours_retard} jours ({facture.montant_ttc:,.0f} MAD)',
            'url': facture.get_absolute_url(),
            'date': facture.date_echeance.isoformat(),
        })

    return JsonResponse({
        'alerts': alerts[:20],  # Limiter à 20 alertes
        'count': len(alerts)
    })

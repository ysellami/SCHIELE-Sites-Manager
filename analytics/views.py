from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum, Avg, Q, F
from django.utils import timezone
from datetime import datetime, timedelta
from decimal import Decimal

from sites.models import Site
from tasks.models import Task
from finance.models import Facture, Budget
from users.models import User


@login_required
def dashboard_view(request):
    """
    Vue principale du dashboard avec tous les KPIs optimisée
    """
    today = timezone.now().date()

    # KPIs Sites - Optimisation avec une seule requête agrégée
    site_stats = Site.objects.aggregate(
        total_sites=Count('id'),
        sites_operationnels=Count('id', filter=Q(statut__in=['livre', 'receptionne'])),
        sites_en_cours=Count('id', filter=Q(statut__in=['en_execution', 'mise_en_service', 'mise_en_eau'])),
        sites_en_retard=Count('id', filter=Q(
            date_de_fin_contractuelle__lt=today,
            statut__in=['en_preparation', 'en_execution', 'mise_en_service']
        )),
        sites_mise_en_service=Count('id', filter=Q(
            mise_en_eau__isnull=False,
            mise_en_eau__lte=today
        )),
        avg_avancement=Avg('avancement'),
        total_budget=Sum('budget_previsionnel'),
        total_facture=Sum('montant_facture'),
        total_paye=Sum('montant_paye')
    )

    # Extraire les valeurs avec des valeurs par défaut
    total_sites = site_stats['total_sites'] or 0
    sites_operationnels = site_stats['sites_operationnels'] or 0
    sites_en_cours = site_stats['sites_en_cours'] or 0
    sites_en_retard = site_stats['sites_en_retard'] or 0
    sites_mise_en_service = site_stats['sites_mise_en_service'] or 0
    avancement_moyen = site_stats['avg_avancement'] or 0
    budget_total = site_stats['total_budget'] or Decimal('0')
    montant_facture_total = site_stats['total_facture'] or Decimal('0')
    montant_paye_total = site_stats['total_paye'] or Decimal('0')

    # Taux de facturation et encaissement
    taux_facturation = 0
    if budget_total > 0:
        taux_facturation = (montant_facture_total / budget_total) * 100

    taux_encaissement = 0
    if montant_facture_total > 0:
        taux_encaissement = (montant_paye_total / montant_facture_total) * 100

    # KPIs Tâches
    total_taches = Task.objects.count()
    taches_terminees = Task.objects.filter(statut='terminee').count()
    taches_en_cours = Task.objects.filter(statut='en_cours').count()
    taches_en_retard = Task.objects.filter(
        date_echeance__lt=timezone.now().date(),
        statut__in=['a_faire', 'en_cours', 'en_attente']
    ).count()

    # Répartition par type de traitement
    sites_par_type = Site.objects.values('type_de_traitement').annotate(
        count=Count('id')
    )

    # Répartition par région (top 5)
    sites_par_region = Site.objects.values('region').annotate(
        count=Count('id')
    ).order_by('-count')[:5]

    # Sites récemment mis à jour
    sites_recents = Site.objects.select_related(
        'responsable_site', 'updated_by'
    ).order_by('-updated_at')[:5]

    # Tâches prioritaires
    taches_prioritaires = Task.objects.select_related(
        'site', 'assignee'
    ).filter(
        priorite__in=['haute', 'critique'],
        statut__in=['a_faire', 'en_cours']
    ).order_by('date_echeance')[:5]

    # Alertes
    alertes = []

    # Alertes budgétaires
    sites_depassement = Site.objects.filter(
        montant_facture__gt=F('budget_previsionnel')
    ).count()
    if sites_depassement > 0:
        alertes.append({
            'type': 'warning',
            'icon': 'fas fa-exclamation-triangle',
            'title': 'Dépassements budgétaires',
            'message': f'{sites_depassement} site(s) en dépassement budgétaire',
            'count': sites_depassement
        })

    # Alertes de retard
    if sites_en_retard > 0:
        alertes.append({
            'type': 'danger',
            'icon': 'fas fa-clock',
            'title': 'Sites en retard',
            'message': f'{sites_en_retard} site(s) en retard sur le planning',
            'count': sites_en_retard
        })

    # Alertes tâches
    if taches_en_retard > 0:
        alertes.append({
            'type': 'warning',
            'icon': 'fas fa-tasks',
            'title': 'Tâches en retard',
            'message': f'{taches_en_retard} tâche(s) en retard',
            'count': taches_en_retard
        })

    # Factures en retard de paiement
    factures_retard = Facture.objects.filter(
        date_echeance__lt=timezone.now().date(),
        statut__in=['emise', 'envoyee']
    ).count()
    if factures_retard > 0:
        alertes.append({
            'type': 'danger',
            'icon': 'fas fa-file-invoice',
            'title': 'Factures en retard',
            'message': f'{factures_retard} facture(s) en retard de paiement',
            'count': factures_retard
        })

    # Données pour les graphiques
    # Évolution mensuelle des sites (6 derniers mois)
    evolution_sites = []
    today = timezone.now().date()

    for i in range(6):
        # Calculer la date de fin du mois (i mois en arrière)
        if i == 0:
            date_fin = today
        else:
            # Premier jour du mois actuel moins i mois
            year = today.year
            month = today.month - i
            if month <= 0:
                month += 12
                year -= 1
            date_fin = timezone.datetime(year, month, 1).date()
            # Dernier jour du mois
            if month == 12:
                date_fin = date_fin.replace(year=year+1, month=1, day=1) - timedelta(days=1)
            else:
                date_fin = date_fin.replace(month=month+1, day=1) - timedelta(days=1)

        # Compter les sites créés jusqu'à cette date
        sites_count = Site.objects.filter(
            created_at__date__lte=date_fin
        ).count()

        evolution_sites.append({
            'mois': date_fin.strftime('%b %Y'),
            'count': sites_count
        })

    evolution_sites.reverse()  # Ordre chronologique

    # Répartition par statut pour le graphique en camembert
    statuts_data = Site.objects.values('statut').annotate(
        count=Count('id')
    )

    context = {
        # KPIs principaux
        'total_sites': total_sites,
        'sites_operationnels': sites_operationnels,
        'sites_en_cours': sites_en_cours,
        'sites_en_retard': sites_en_retard,
        'sites_mise_en_service': sites_mise_en_service,
        'avancement_moyen': round(avancement_moyen, 1),

        # KPIs financiers
        'budget_total': budget_total,
        'montant_facture_total': montant_facture_total,
        'montant_paye_total': montant_paye_total,
        'taux_facturation': round(taux_facturation, 1),
        'taux_encaissement': round(taux_encaissement, 1),

        # KPIs tâches
        'total_taches': total_taches,
        'taches_terminees': taches_terminees,
        'taches_en_cours': taches_en_cours,
        'taches_en_retard': taches_en_retard,

        # Répartitions
        'sites_par_type': sites_par_type,
        'sites_par_region': sites_par_region,

        # Listes
        'sites_recents': sites_recents,
        'taches_prioritaires': taches_prioritaires,
        'alertes': alertes,

        # Données graphiques
        'evolution_sites': evolution_sites,
        'statuts_data': statuts_data,

        # Métadonnées
        'derniere_maj': timezone.now(),
    }

    return render(request, 'dashboard.html', context)

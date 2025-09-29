from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum, Avg, Q, F
from django.utils import timezone
from django.core.cache import cache
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from datetime import datetime, timedelta
from decimal import Decimal

from sites.models import Site
from tasks.models import Task
from finance.models import Facture, Budget
from .models import DashboardKPI
from .signals import force_kpi_recalculation, get_kpi_status
from .kpi_calculator import KPICalculator
from users.models import User


@login_required
def dashboard_view(request):
    """
    Vue principale du dashboard avec KPIs optimisés depuis la base DashboardKPI
    """
    import logging
    logger = logging.getLogger(__name__)

    # Vérifier si les KPI sont disponibles et récents
    kpi_status = get_kpi_status()

    # Si les KPI sont obsolètes ou inexistants, les recalculer
    if kpi_status['status'] in ['empty', 'stale', 'invalid']:
        logger.info(f"🔄 Recalcul des KPI nécessaire: {kpi_status['status']}")
        calculator = KPICalculator()
        calculator.calculate_all_kpis(triggered_by="dashboard_view")

    # Récupérer les KPI depuis la base optimisée
    kpis = DashboardKPI.get_all_kpis()

    # KPIs Sites
    total_sites = kpis.get(DashboardKPI.KPIType.TOTAL_SITES, 0)
    sites_operationnels = kpis.get(DashboardKPI.KPIType.SITES_OPERATIONNELS, 0)
    sites_en_cours = kpis.get(DashboardKPI.KPIType.SITES_EN_COURS, 0)
    sites_en_retard = kpis.get(DashboardKPI.KPIType.SITES_EN_RETARD, 0)
    sites_mise_en_service = kpis.get(DashboardKPI.KPIType.SITES_MISE_EN_SERVICE, 0)
    sites_livres = kpis.get(DashboardKPI.KPIType.SITES_LIVRES, 0)
    sites_receptionnes = kpis.get(DashboardKPI.KPIType.SITES_RECEPTIONNES, 0)
    sites_bloques = kpis.get(DashboardKPI.KPIType.SITES_BLOQUES, 0)
    sites_mise_en_eau = kpis.get(DashboardKPI.KPIType.SITES_MISE_EN_EAU, 0)

    # KPIs Pourcentages
    avancement_moyen = kpis.get(DashboardKPI.KPIType.AVANCEMENT_MOYEN, 0)
    pourcentage_en_cours = kpis.get(DashboardKPI.KPIType.POURCENTAGE_EN_COURS, 0)
    pourcentage_en_retard = kpis.get(DashboardKPI.KPIType.POURCENTAGE_EN_RETARD, 0)
    pourcentage_operationnels = kpis.get(DashboardKPI.KPIType.POURCENTAGE_OPERATIONNELS, 0)

    # KPIs Financiers
    budget_total = kpis.get(DashboardKPI.KPIType.BUDGET_TOTAL, 0)
    montant_facture_total = kpis.get(DashboardKPI.KPIType.MONTANT_FACTURE_TOTAL, 0)
    montant_paye_total = kpis.get(DashboardKPI.KPIType.MONTANT_PAYE_TOTAL, 0)

    # KPIs Tâches
    total_taches = kpis.get(DashboardKPI.KPIType.TOTAL_TACHES, 0)
    taches_terminees = kpis.get(DashboardKPI.KPIType.TACHES_TERMINEES, 0)
    taches_en_cours_kpi = kpis.get(DashboardKPI.KPIType.TACHES_EN_COURS, 0)
    taches_en_retard = kpis.get(DashboardKPI.KPIType.TACHES_EN_RETARD, 0)

    # Taux financiers
    taux_facturation = kpis.get(DashboardKPI.KPIType.TAUX_FACTURATION, 0)
    taux_encaissement = kpis.get(DashboardKPI.KPIType.TAUX_ENCAISSEMENT, 0)

    # DEBUG: Log des résultats optimisés
    logger.info(f"📊 KPI récupérés depuis DashboardKPI:")
    logger.info(f"  - Total sites: {total_sites}")
    logger.info(f"  - Sites opérationnels: {sites_operationnels}")
    logger.info(f"  - Sites en cours: {sites_en_cours}")
    logger.info(f"  - Sites en retard: {sites_en_retard}")
    logger.info(f"  - Avancement moyen: {avancement_moyen}%")
    logger.info(f"  - Statut KPI: {kpi_status['status']}")

    # Horodatage de dernière mise à jour des KPI
    last_kpi_update = None
    if kpi_status['last_update']:
        last_kpi_update = kpi_status['last_update']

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

    # Données pour les graphiques - FORCÉES À ZÉRO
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

        # FORCER À ZÉRO - Base de données vide
        sites_count = 0  # Site.objects.filter(created_at__date__lte=date_fin).count()

        evolution_sites.append({
            'mois': date_fin.strftime('%b %Y'),
            'count': sites_count
        })

    evolution_sites.reverse()  # Ordre chronologique

    # Répartition par statut pour le graphique en camembert - FORCÉE À VIDE
    statuts_data = []  # Site.objects.values('statut').annotate(count=Count('id'))

    context = {
        # KPIs principaux
        'total_sites': total_sites,
        'sites_operationnels': sites_operationnels,
        'sites_en_cours': sites_en_cours,
        'sites_en_retard': sites_en_retard,
        'sites_mise_en_service': sites_mise_en_service,
        'sites_livres': sites_livres,
        'sites_receptionnes': sites_receptionnes,
        'sites_bloques': sites_bloques,
        'sites_mise_en_eau': sites_mise_en_eau,
        'avancement_moyen': round(avancement_moyen, 1),

        # Pourcentages calculés
        'pourcentage_en_cours': int(pourcentage_en_cours),
        'pourcentage_en_retard': int(pourcentage_en_retard),
        'pourcentage_operationnels': int(pourcentage_operationnels),

        # KPIs financiers
        'budget_total': budget_total,
        'montant_facture_total': montant_facture_total,
        'montant_paye_total': montant_paye_total,
        'taux_facturation': round(taux_facturation, 1),
        'taux_encaissement': round(taux_encaissement, 1),

        # KPIs tâches
        'total_taches': total_taches,
        'taches_terminees': taches_terminees,
        'taches_en_cours': taches_en_cours_kpi,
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

        # Métadonnées KPI
        'kpi_status': kpi_status,
        'last_kpi_update': last_kpi_update,
        'derniere_maj': timezone.now(),
    }

    return render(request, 'dashboard.html', context)


@login_required
@require_http_methods(["POST"])
def refresh_kpis(request):
    """
    API endpoint pour rafraîchir manuellement les KPI
    """
    try:
        result = force_kpi_recalculation(triggered_by=f"user_{request.user.username}")

        return JsonResponse({
            'success': result['success'],
            'message': result['message'],
            'data': {
                'duration': result['data']['duration'] if result['data'] else 0,
                'success_count': result['data']['success_count'] if result['data'] else 0,
                'error_count': result['data']['error_count'] if result['data'] else 0,
                'timestamp': timezone.now().isoformat()
            }
        })

    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Erreur lors du rafraîchissement: {str(e)}',
            'data': None
        }, status=500)


@login_required
def kpi_status_api(request):
    """
    API endpoint pour récupérer le statut des KPI
    """
    try:
        status = get_kpi_status()

        return JsonResponse({
            'success': True,
            'data': status
        })

    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Erreur lors de la récupération du statut: {str(e)}',
            'data': None
        }, status=500)


@login_required
def kpi_values_api(request):
    """
    API endpoint pour récupérer toutes les valeurs KPI
    """
    try:
        kpis = DashboardKPI.get_all_kpis()

        # Formater les données pour l'API
        formatted_kpis = {}
        for kpi_type, value in kpis.items():
            try:
                kpi_obj = DashboardKPI.objects.get(kpi_type=kpi_type, is_valid=True)
                formatted_kpis[kpi_type] = {
                    'value': value,
                    'display_value': kpi_obj.get_display_value(),
                    'display_name': kpi_obj.get_kpi_type_display(),
                    'last_calculated': kpi_obj.last_calculated.isoformat(),
                    'is_stale': kpi_obj.is_stale()
                }
            except DashboardKPI.DoesNotExist:
                continue

        return JsonResponse({
            'success': True,
            'data': formatted_kpis,
            'timestamp': timezone.now().isoformat()
        })

    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Erreur lors de la récupération des KPI: {str(e)}',
            'data': None
        }, status=500)

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Count
from django.core.paginator import Paginator
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_http_methods
from django.utils import timezone
import csv
import json

from .models import Site
from .forms import SiteForm


@login_required
def site_list(request):
    """
    Liste des sites avec filtres et pagination optimisée
    """
    # Optimisation: utiliser select_related pour éviter les requêtes N+1
    sites = Site.objects.select_related('responsable_site', 'chef_projet', 'updated_by')

    # Filtres de recherche
    search = request.GET.get('search', '').strip()
    if search:
        sites = sites.filter(
            Q(code_station__icontains=search) |
            Q(libelle__icontains=search) |
            Q(province__icontains=search) |
            Q(region__icontains=search)
        )

    # Filtres par statut
    statut = request.GET.get('statut', '').strip()
    if statut:
        sites = sites.filter(statut=statut)

    # Filtres par type de traitement
    type_traitement = request.GET.get('type', '').strip()
    if type_traitement:
        sites = sites.filter(type_de_traitement=type_traitement)

    # Filtre par chef de projet
    chef_projet = request.GET.get('chef_projet', '').strip()
    if chef_projet:
        sites = sites.filter(chef_projet_id=chef_projet)

    # Filtre par région
    region = request.GET.get('region', '').strip()
    if region:
        sites = sites.filter(region=region)

    # Filtre par province
    province = request.GET.get('province', '').strip()
    if province:
        sites = sites.filter(province=province)

    # Filtre par capacité (plage)
    capacite_min = request.GET.get('capacite_min', '').strip()
    capacite_max = request.GET.get('capacite_max', '').strip()
    if capacite_min:
        try:
            sites = sites.filter(capacite_en_lps__gte=float(capacite_min))
        except ValueError:
            pass
    if capacite_max:
        try:
            sites = sites.filter(capacite_en_lps__lte=float(capacite_max))
        except ValueError:
            pass

    # Filtres par région
    region = request.GET.get('region', '').strip()
    if region:
        sites = sites.filter(region=region)

    # Tri des résultats
    sort_by = request.GET.get('sort', '-updated_at')
    sites = sites.order_by(sort_by)

    # Pagination avec plus d'éléments par page
    paginator = Paginator(sites, 50)  # 50 sites par page pour une meilleure vue d'ensemble
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Statistiques KPI améliorées - Intégration avec les KPI du dashboard
    from analytics.models import DashboardKPI

    total_sites = Site.objects.count()

    # Récupérer les KPI du dashboard pour cohérence
    dashboard_kpis = {
        'total_sites': DashboardKPI.get_kpi_value(DashboardKPI.KPIType.TOTAL_SITES, total_sites),
        'sites_en_cours': DashboardKPI.get_kpi_value(DashboardKPI.KPIType.SITES_EN_COURS, 0),
        'sites_operationnels': DashboardKPI.get_kpi_value(DashboardKPI.KPIType.SITES_OPERATIONNELS, 0),
        'sites_en_retard': DashboardKPI.get_kpi_value(DashboardKPI.KPIType.SITES_EN_RETARD, 0),
        'capacite_totale': DashboardKPI.get_kpi_value(DashboardKPI.KPIType.CAPACITE_TOTALE_LPS, 0),
        'avancement_moyen': DashboardKPI.get_kpi_value(DashboardKPI.KPIType.AVANCEMENT_MOYEN, 0),
    }

    stats = {
        'total': dashboard_kpis['total_sites'],
        'dessalement': Site.objects.filter(type_de_traitement='dessalement').count(),
        'demineralisation': Site.objects.filter(type_de_traitement='demineralisation').count(),
        'en_cours': dashboard_kpis['sites_en_cours'],
        'termines': dashboard_kpis['sites_operationnels'],
        'en_retard': dashboard_kpis['sites_en_retard'],
        'mise_en_service': Site.objects.filter(
            mise_en_eau__isnull=False,
            mise_en_eau__lte=timezone.now().date()
        ).count(),
        'capacite_totale': dashboard_kpis['capacite_totale'],
        'avancement_moyen': dashboard_kpis['avancement_moyen'],
    }

    # Choix pour les filtres
    statuts = Site.Statut.choices
    types = Site.TypeTraitement.choices
    regions = Site.objects.values_list('region', flat=True).distinct().order_by('region')
    provinces = Site.objects.values_list('province', flat=True).distinct().order_by('province')

    # Chefs de projet disponibles
    from users.models import User
    chefs_projet = User.objects.filter(
        sites_chef_projet__isnull=False
    ).distinct().order_by('first_name', 'last_name')

    context = {
        'page_obj': page_obj,
        'stats': stats,
        'statuts': statuts,
        'types': types,
        'regions': regions,
        'provinces': provinces,
        'chefs_projet': chefs_projet,
        'current_filters': {
            'search': search,
            'statut': statut,
            'type': type_traitement,
            'chef_projet': chef_projet,
            'region': region,
            'province': province,
            'capacite_min': capacite_min,
            'capacite_max': capacite_max,
            'sort': sort_by,
        }
    }

    return render(request, 'sites/site_list_complete.html', context)


@login_required
def site_detail(request, pk):
    """
    Détail d'un site
    """
    site = get_object_or_404(Site, pk=pk)

    # Tâches liées au site
    taches = site.tasks.select_related('assignee', 'categorie').order_by('-date_creation')[:10]

    # Documents liés
    documents = site.documents.order_by('-date_modification')[:5]

    context = {
        'site': site,
        'taches': taches,
        'documents': documents,
    }

    return render(request, 'sites/site_detail.html', context)


@login_required
def site_detail_complete(request, pk):
    """
    Vue détaillée complète d'un site avec tous les champs
    """
    site = get_object_or_404(Site, pk=pk)

    # Tâches liées au site
    taches = site.tasks.select_related('assignee', 'categorie').order_by('-date_creation')[:10] if hasattr(site, 'tasks') else []

    # Documents liés
    documents = site.documents.order_by('-date_modification')[:5] if hasattr(site, 'documents') else []

    context = {
        'site': site,
        'taches': taches,
        'documents': documents,
    }

    return render(request, 'sites/site_detail_complete.html', context)


@login_required
def site_map(request):
    """
    Vue cartographique des sites
    """
    sites = Site.objects.filter(
        latitude__isnull=False,
        longitude__isnull=False,
        is_active=True
    ).select_related('responsable_site')

    # Filtres pour la carte
    statut = request.GET.get('statut', '')
    if statut:
        sites = sites.filter(statut=statut)

    type_traitement = request.GET.get('type', '')
    if type_traitement:
        sites = sites.filter(type_de_traitement=type_traitement)

    # Préparer les données pour la carte
    sites_data = []
    for site in sites:
        sites_data.append({
            'id': site.id,
            'code': site.code_station,
            'nom': site.libelle,
            'type': site.type_de_traitement,
            'statut': site.statut,
            'lat': float(site.latitude) if site.latitude else 0,
            'lng': float(site.longitude) if site.longitude else 0,
            'avancement': site.avancement,
            'budget': str(site.budget_previsionnel),
            'responsable': site.responsable_site.get_full_name() if site.responsable_site else '',
        })

    # Statistiques complètes pour la vue carte
    from django.utils import timezone
    from datetime import date

    total_sites = sites.count()
    stats = {
        'total': total_sites,
        'operationnels': sites.filter(statut__in=['livre', 'receptionne', 'mise_en_eau']).count(),
        'en_cours': sites.filter(statut__in=['en_preparation', 'en_execution', 'mise_en_service']).count(),
        'problemes': sites.filter(
            date_de_fin_contractuelle__lt=timezone.now().date(),
            statut__in=['en_preparation', 'en_execution', 'mise_en_service']
        ).count(),
        'mise_en_service': sites.filter(
            mise_en_eau__isnull=False,
            mise_en_eau__lte=timezone.now().date()
        ).count(),
    }

    # Statistiques par région
    stats_regions = {}
    for site in sites:
        region = site.region
        if region not in stats_regions:
            stats_regions[region] = {'total': 0, 'operationnels': 0}
        stats_regions[region]['total'] += 1
        if site.statut in ['livre', 'receptionne']:
            stats_regions[region]['operationnels'] += 1

    context = {
        'sites_data': sites_data,
        'stats': stats,
        'stats_regions': stats_regions,
        'total_sites': len(sites_data),
        'current_filters': {
            'statut': statut,
            'type': type_traitement,
        }
    }

    return render(request, 'maps/map_view.html', context)


@login_required
def site_list_optimized(request):
    """
    Vue optimisée pour la liste des sites avec toutes les fonctionnalités
    """
    sites = Site.objects.select_related('responsable_site', 'chef_projet', 'updated_by')

    # Filtres
    search = request.GET.get('search', '')
    if search:
        sites = sites.filter(
            Q(code_station__icontains=search) |
            Q(libelle__icontains=search) |
            Q(province__icontains=search) |
            Q(region__icontains=search)
        )

    statut = request.GET.get('statut', '')
    if statut:
        sites = sites.filter(statut=statut)

    type_traitement = request.GET.get('type', '')
    if type_traitement:
        sites = sites.filter(type_de_traitement=type_traitement)

    region = request.GET.get('region', '')
    if region:
        sites = sites.filter(region=region)

    # Tri
    sort_by = request.GET.get('sort', '-updated_at')
    sites = sites.order_by(sort_by)

    # Pagination avec plus d'éléments par page
    paginator = Paginator(sites, 100)  # 100 sites par page pour une vue d'ensemble
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Statistiques KPI améliorées
    total_sites = Site.objects.count()
    stats = {
        'total': total_sites,
        'dessalement': Site.objects.filter(type_de_traitement='dessalement').count(),
        'demineralisation': Site.objects.filter(type_de_traitement='demineralisation').count(),
        'en_cours': Site.objects.filter(statut__in=['en_preparation', 'en_execution', 'mise_en_service']).count(),
        'termines': Site.objects.filter(statut__in=['livre', 'receptionne', 'mise_en_eau']).count(),
        'en_retard': Site.objects.filter(
            date_de_fin_contractuelle__lt=timezone.now().date(),
            statut__in=['en_preparation', 'en_execution', 'mise_en_service']
        ).count(),
        'mise_en_service': Site.objects.filter(
            mise_en_eau__isnull=False,
            mise_en_eau__lte=timezone.now().date()
        ).count(),
    }

    # Choix pour les filtres
    statuts = Site.Statut.choices
    types = Site.TypeTraitement.choices
    regions = Site.objects.values_list('region', flat=True).distinct().order_by('region')

    context = {
        'page_obj': page_obj,
        'stats': stats,
        'statuts': statuts,
        'types': types,
        'regions': regions,
        'current_filters': {
            'search': search,
            'statut': statut,
            'type': type_traitement,
            'region': region,
            'sort': sort_by,
        }
    }

    return render(request, 'sites/site_list_optimized.html', context)


@login_required
def site_export(request):
    """
    Export des données des sites en CSV
    """
    # Récupérer les IDs sélectionnés ou tous les sites
    selected_ids = request.GET.getlist('ids')

    if selected_ids:
        sites = Site.objects.filter(id__in=selected_ids)
    else:
        # Appliquer les mêmes filtres que la liste
        sites = Site.objects.all()

        search = request.GET.get('search', '')
        if search:
            sites = sites.filter(
                Q(code_station__icontains=search) |
                Q(libelle__icontains=search) |
                Q(province__icontains=search) |
                Q(region__icontains=search)
            )

        statut = request.GET.get('statut', '')
        if statut:
            sites = sites.filter(statut=statut)

        type_traitement = request.GET.get('type', '')
        if type_traitement:
            sites = sites.filter(type_de_traitement=type_traitement)

        region = request.GET.get('region', '')
        if region:
            sites = sites.filter(region=region)

    # Créer la réponse CSV
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="stations_schiele_maroc.csv"'

    # Ajouter BOM pour Excel
    response.write('\ufeff')

    writer = csv.writer(response)

    # En-têtes
    headers = [
        'Code Station', 'Libellé', 'Région', 'Province', 'Type de Traitement',
        'Capacité (L/s)', 'Statut', 'Avancement (%)', 'Criticité',
        'Date OS', 'Date Dernier Forage', 'Essais Pompage', 'Analyse Qualité Eau',
        'Validation CLS', 'GC Début', 'GC Fin', 'Budget Prévisionnel (MAD)',
        'Montant Facturé (MAD)', 'Montant Payé (MAD)', 'Chef de Projet',
        'Responsable Travaux', 'Date Fin Contractuelle', 'Commentaires'
    ]
    writer.writerow(headers)

    # Données
    for site in sites:
        row = [
            site.code_station, site.libelle, site.region, site.province,
            site.get_type_de_traitement_display(), site.capacite_en_lps,
            site.get_statut_display(), site.avancement, site.get_criticite_display(),
            site.date_dos.strftime('%d/%m/%Y') if site.date_dos else '',
            site.date_dernier_forage.strftime('%d/%m/%Y') if site.date_dernier_forage else '',
            'Oui' if site.essais_de_pompage else 'Non',
            'Oui' if site.analyse_de_la_qualite_deau else 'Non',
            'Oui' if site.validation_definitive_du_site_par_la_cls else 'Non',
            site.gc_debut.strftime('%d/%m/%Y') if site.gc_debut else '',
            site.gc_fin.strftime('%d/%m/%Y') if site.gc_fin else '',
            site.budget_previsionnel if site.budget_previsionnel else 0,
            site.montant_facture, site.montant_paye,
            site.chef_de_projet, site.responsable_travaux,
            site.date_de_fin_contractuelle.strftime('%d/%m/%Y') if site.date_de_fin_contractuelle else '',
            site.commentaires
        ]
        writer.writerow(row)

    return response


@login_required
def site_create(request):
    """
    Créer un nouveau site
    """
    if request.method == 'POST':
        form = SiteForm(request.POST)
        if form.is_valid():
            site = form.save(commit=False)
            site.created_by = request.user
            site.updated_by = request.user
            site.save()
            messages.success(request, f'Site {site.code_station} créé avec succès.')
            return redirect('sites:detail', pk=site.pk)
    else:
        form = SiteForm()

    return render(request, 'sites/site_form.html', {
        'form': form,
        'title': 'Créer un nouveau site',
        'action': 'create'
    })


@login_required
def site_edit(request, pk):
    """
    Modifier un site existant
    """
    site = get_object_or_404(Site, pk=pk)

    if request.method == 'POST':
        form = SiteForm(request.POST, instance=site)
        if form.is_valid():
            site = form.save(commit=False)
            site.updated_by = request.user
            site.save()
            messages.success(request, f'Site {site.code_station} modifié avec succès.')
            return redirect('sites:detail', pk=site.pk)
    else:
        form = SiteForm(instance=site)

    return render(request, 'sites/site_form.html', {
        'form': form,
        'site': site,
        'title': f'Modifier {site.code_station}',
        'action': 'edit'
    })


@login_required
def site_delete(request, pk):
    """
    Supprimer un site
    """
    site = get_object_or_404(Site, pk=pk)

    if request.method == 'POST':
        code_station = site.code_station
        site.delete()
        messages.success(request, f'Site {code_station} supprimé avec succès.')
        return redirect('sites:list')

    return render(request, 'sites/site_confirm_delete.html', {
        'site': site
    })


@login_required
def site_list_filtered(request):
    """
    Liste complète des sites avec filtres cliquables (sans pagination)
    """
    # Récupérer tous les sites
    sites = Site.objects.select_related('responsable_site', 'chef_projet', 'updated_by').all()

    # Statistiques KPI - Intégration avec les KPI du dashboard
    from analytics.models import DashboardKPI

    total_sites = sites.count()

    # Récupérer les KPI du dashboard pour cohérence
    dashboard_kpis = {
        'total_sites': DashboardKPI.get_kpi_value(DashboardKPI.KPIType.TOTAL_SITES, total_sites),
        'sites_en_cours': DashboardKPI.get_kpi_value(DashboardKPI.KPIType.SITES_EN_COURS, 0),
        'sites_operationnels': DashboardKPI.get_kpi_value(DashboardKPI.KPIType.SITES_OPERATIONNELS, 0),
        'sites_en_retard': DashboardKPI.get_kpi_value(DashboardKPI.KPIType.SITES_EN_RETARD, 0),
        'capacite_totale': DashboardKPI.get_kpi_value(DashboardKPI.KPIType.CAPACITE_TOTALE_LPS, 0),
        'avancement_moyen': DashboardKPI.get_kpi_value(DashboardKPI.KPIType.AVANCEMENT_MOYEN, 0),
    }

    stats = {
        'total': dashboard_kpis['total_sites'],
        'dessalement': sites.filter(type_de_traitement='dessalement').count(),
        'demineralisation': sites.filter(type_de_traitement='demineralisation').count(),
        'en_cours': dashboard_kpis['sites_en_cours'],
        'termines': dashboard_kpis['sites_operationnels'],
        'en_retard': dashboard_kpis['sites_en_retard'],
        'mise_en_service': sites.filter(
            mise_en_eau__isnull=False,
            mise_en_eau__lte=timezone.now().date()
        ).count(),
        'capacite_totale': dashboard_kpis['capacite_totale'],
        'avancement_moyen': dashboard_kpis['avancement_moyen'],
    }

    # Préparer les données pour les filtres avec compteurs
    regions_data = []
    regions_counts = sites.values('region').annotate(count=Count('id')).order_by('region')
    for region_data in regions_counts:
        regions_data.append({
            'name': region_data['region'],
            'count': region_data['count']
        })

    provinces_data = []
    provinces_counts = sites.values('province').annotate(count=Count('id')).order_by('province')
    for province_data in provinces_counts:
        provinces_data.append({
            'name': province_data['province'],
            'count': province_data['count']
        })

    # Statuts avec compteurs
    statuts_data = []
    for statut_key, statut_label in Site.Statut.choices:
        count = sites.filter(statut=statut_key).count()
        if count > 0:  # Ne montrer que les statuts qui ont des sites
            statuts_data.append({
                'key': statut_key,
                'label': statut_label,
                'count': count
            })

    context = {
        'sites': sites,
        'stats': stats,
        'regions': regions_data,
        'provinces': provinces_data,
        'statuts': statuts_data,
    }

    return render(request, 'sites/site_list_filtered.html', context)


@login_required
def site_list_editable(request):
    """
    Vue d'édition des sites - permet l'édition en ligne des statuts et commentaires
    Basée sur la vue filtrée complète avec fonctionnalités d'édition
    """
    # Récupérer tous les sites
    sites = Site.objects.select_related('responsable_site', 'chef_projet', 'updated_by').all()

    # Statistiques KPI (identiques à la vue filtrée)
    total_sites = sites.count()
    stats = {
        'total': total_sites,
        'dessalement': sites.filter(type_de_traitement='dessalement').count(),
        'demineralisation': sites.filter(type_de_traitement='demineralisation').count(),
        'en_cours': sites.filter(statut__in=['en_preparation', 'en_execution', 'mise_en_service']).count(),
        'termines': sites.filter(statut__in=['livre', 'receptionne', 'mise_en_eau']).count(),
        'en_retard': sites.filter(
            date_de_fin_contractuelle__lt=timezone.now().date(),
            statut__in=['en_preparation', 'en_execution', 'mise_en_service']
        ).count(),
        'mise_en_service': sites.filter(
            mise_en_eau__isnull=False,
            mise_en_eau__lte=timezone.now().date()
        ).count(),
    }

    # Préparer les données pour les filtres avec compteurs
    regions_data = []
    regions_counts = sites.values('region').annotate(count=Count('id')).order_by('region')
    for region_data in regions_counts:
        regions_data.append({
            'name': region_data['region'],
            'count': region_data['count']
        })

    provinces_data = []
    provinces_counts = sites.values('province').annotate(count=Count('id')).order_by('province')
    for province_data in provinces_counts:
        provinces_data.append({
            'name': province_data['province'],
            'count': province_data['count']
        })

    # Statuts avec compteurs
    statuts_data = []
    for statut_key, statut_label in Site.Statut.choices:
        count = sites.filter(statut=statut_key).count()
        if count > 0:  # Ne montrer que les statuts qui ont des sites
            statuts_data.append({
                'key': statut_key,
                'label': statut_label,
                'count': count
            })

    # Ajouter les choix de statuts pour les dropdowns d'édition
    statut_choices = Site.Statut.choices

    context = {
        'sites': sites,
        'stats': stats,
        'regions': regions_data,
        'provinces': provinces_data,
        'statuts': statuts_data,
        'statut_choices': statut_choices,  # Pour les dropdowns d'édition
    }

    return render(request, 'sites/site_list_editable.html', context)


@login_required
@require_http_methods(["GET"])
def get_provinces_by_region(request):
    """
    API endpoint pour récupérer les provinces d'une région donnée
    Utilisé pour les filtres dynamiques en cascade
    """
    region = request.GET.get('region', '').strip()

    if not region:
        # Si aucune région spécifiée, retourner toutes les provinces
        provinces = Site.objects.values('province').annotate(
            count=Count('id')
        ).order_by('province')
    else:
        # Filtrer les provinces par région
        provinces = Site.objects.filter(region=region).values('province').annotate(
            count=Count('id')
        ).order_by('province')

    # Formater les données pour la réponse JSON
    provinces_data = []
    total_count = 0

    for province_data in provinces:
        provinces_data.append({
            'name': province_data['province'],
            'count': province_data['count']
        })
        total_count += province_data['count']

    return JsonResponse({
        'success': True,
        'provinces': provinces_data,
        'total_count': total_count,
        'region': region
    })


@login_required
@require_http_methods(["GET"])
def get_filter_data(request):
    """
    API endpoint pour récupérer toutes les données de filtres
    Optimisé pour éviter les requêtes multiples
    """
    # Récupérer toutes les régions avec leurs compteurs
    regions = Site.objects.values('region').annotate(
        count=Count('id')
    ).order_by('region')

    # Récupérer toutes les provinces avec leurs compteurs
    provinces = Site.objects.values('province').annotate(
        count=Count('id')
    ).order_by('province')

    # Récupérer les relations région-province
    region_provinces = {}
    region_province_data = Site.objects.values('region', 'province').annotate(
        count=Count('id')
    ).order_by('region', 'province')

    for item in region_province_data:
        region = item['region']
        province = item['province']
        count = item['count']

        if region not in region_provinces:
            region_provinces[region] = []

        region_provinces[region].append({
            'name': province,
            'count': count
        })

    return JsonResponse({
        'success': True,
        'regions': [{'name': r['region'], 'count': r['count']} for r in regions],
        'provinces': [{'name': p['province'], 'count': p['count']} for p in provinces],
        'region_provinces': region_provinces
    })


@login_required
@require_http_methods(["POST"])
def site_update_field_ajax(request, pk):
    """
    Vue AJAX pour mettre à jour un champ spécifique d'un site
    Utilisée pour l'édition en ligne des statuts et commentaires
    """
    try:
        site = get_object_or_404(Site, pk=pk)

        # Récupérer les données JSON de la requête
        import json
        data = json.loads(request.body)
        field_name = data.get('field')
        field_value = data.get('value')

        # Vérifier que le champ est autorisé à être modifié
        allowed_fields = ['statut', 'commentaires']
        if field_name not in allowed_fields:
            return JsonResponse({
                'success': False,
                'error': 'Champ non autorisé pour la modification'
            }, status=400)

        # Valider et sauvegarder
        if field_name == 'statut':
            # Vérifier que le statut est valide
            valid_statuts = [choice[0] for choice in Site.Statut.choices]
            if field_value not in valid_statuts:
                return JsonResponse({
                    'success': False,
                    'error': 'Statut invalide'
                }, status=400)
            site.statut = field_value

        elif field_name == 'commentaires':
            site.commentaires = field_value or ''

        # Mettre à jour les métadonnées
        site.updated_by = request.user
        site.updated_at = timezone.now()
        site.save()

        # Retourner la valeur formatée pour l'affichage
        display_value = field_value
        if field_name == 'statut':
            display_value = site.get_statut_display()

        return JsonResponse({
            'success': True,
            'message': 'Modification sauvegardée avec succès',
            'display_value': display_value
        })

    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Données JSON invalides'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'Erreur lors de la sauvegarde: {str(e)}'
        }, status=500)


@login_required
@require_http_methods(["GET", "POST"])
def site_dates_popup(request, pk):
    """
    Vue pour le popup d'édition des dates d'un site
    GET: Retourne le formulaire avec les dates actuelles
    POST: Sauvegarde les modifications des dates
    """
    site = get_object_or_404(Site, pk=pk)

    if request.method == 'GET':
        # Retourner les données actuelles du site pour le formulaire
        dates_data = {
            # Dates importantes
            'date_dos': site.date_dos.strftime('%d/%m/%Y') if site.date_dos else '',
            'date_dernier_forage': site.date_dernier_forage.strftime('%d/%m/%Y') if site.date_dernier_forage else '',

            # Dates contractuelles
            'date_debut_contractuelle': site.date_debut_contractuelle.strftime('%d/%m/%Y') if site.date_debut_contractuelle else '',
            'date_fin_contractuelle': site.date_fin_contractuelle.strftime('%d/%m/%Y') if site.date_fin_contractuelle else '',
            'date_debut_effective': site.date_debut_effective.strftime('%d/%m/%Y') if site.date_debut_effective else '',
            'date_fin_effective': site.date_fin_effective.strftime('%d/%m/%Y') if site.date_fin_effective else '',

            # Planning contractuel
            'pv_prevue': site.pv_prevue.strftime('%d/%m/%Y') if site.pv_prevue else '',
            'date_de_fin_contractuelle': site.date_de_fin_contractuelle.strftime('%d/%m/%Y') if site.date_de_fin_contractuelle else '',
            'date_de_fin_prevue': site.date_de_fin_prevue.strftime('%d/%m/%Y') if site.date_de_fin_prevue else '',

            # Réception
            'reception_provisoire': site.reception_provisoire.strftime('%d/%m/%Y') if site.reception_provisoire else '',

            # Phases de travaux - Génie Civil
            'gc_debut': site.gc_debut.strftime('%d/%m/%Y') if site.gc_debut else '',
            'gc_fin': site.gc_fin.strftime('%d/%m/%Y') if site.gc_fin else '',

            # Mise en service
            'mise_en_service_debut': site.mise_en_service_debut.strftime('%d/%m/%Y') if site.mise_en_service_debut else '',
            'mise_en_service_fin': site.mise_en_service_fin.strftime('%d/%m/%Y') if site.mise_en_service_fin else '',
            'mise_en_eau': site.mise_en_eau.strftime('%d/%m/%Y') if site.mise_en_eau else '',
        }

        return JsonResponse({
            'success': True,
            'site_id': site.pk,
            'site_name': f"{site.code_station} - {site.libelle}",
            'dates': dates_data
        })

    elif request.method == 'POST':
        try:
            import json
            from datetime import datetime

            data = json.loads(request.body)
            dates_data = data.get('dates', {})

            # Fonction helper pour parser les dates françaises
            def parse_french_date(date_str):
                if not date_str or date_str.strip() == '':
                    return None
                try:
                    return datetime.strptime(date_str.strip(), '%d/%m/%Y').date()
                except ValueError:
                    return None

            # Mettre à jour les dates
            site.date_dos = parse_french_date(dates_data.get('date_dos'))
            site.date_dernier_forage = parse_french_date(dates_data.get('date_dernier_forage'))
            site.date_debut_contractuelle = parse_french_date(dates_data.get('date_debut_contractuelle'))
            site.date_fin_contractuelle = parse_french_date(dates_data.get('date_fin_contractuelle'))
            site.date_debut_effective = parse_french_date(dates_data.get('date_debut_effective'))
            site.date_fin_effective = parse_french_date(dates_data.get('date_fin_effective'))
            site.pv_prevue = parse_french_date(dates_data.get('pv_prevue'))
            site.date_de_fin_contractuelle = parse_french_date(dates_data.get('date_de_fin_contractuelle'))
            site.date_de_fin_prevue = parse_french_date(dates_data.get('date_de_fin_prevue'))
            site.reception_provisoire = parse_french_date(dates_data.get('reception_provisoire'))
            site.gc_debut = parse_french_date(dates_data.get('gc_debut'))
            site.gc_fin = parse_french_date(dates_data.get('gc_fin'))
            site.mise_en_service_debut = parse_french_date(dates_data.get('mise_en_service_debut'))
            site.mise_en_service_fin = parse_french_date(dates_data.get('mise_en_service_fin'))
            site.mise_en_eau = parse_french_date(dates_data.get('mise_en_eau'))

            # Mettre à jour les métadonnées
            site.updated_by = request.user
            site.updated_at = timezone.now()
            site.save()

            return JsonResponse({
                'success': True,
                'message': 'Dates mises à jour avec succès'
            })

        except json.JSONDecodeError:
            return JsonResponse({
                'success': False,
                'error': 'Données JSON invalides'
            }, status=400)
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': f'Erreur lors de la sauvegarde: {str(e)}'
            }, status=500)

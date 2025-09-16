from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.db.models import Count, Q
from django.views.decorators.http import require_http_methods
from django.utils import timezone

from sites.models import Site
from .models import CoucheCartographique, MarqueurPersonnalise


@login_required
def map_view(request):
    """
    Vue principale de la cartographie
    """
    # Filtres
    statut = request.GET.get('statut', '')
    type_traitement = request.GET.get('type', '')
    region = request.GET.get('region', '')

    # Sites avec coordonnées GPS
    sites = Site.objects.filter(
        latitude__isnull=False,
        longitude__isnull=False
    ).select_related('responsable_site')

    # Appliquer les filtres
    if statut:
        sites = sites.filter(statut=statut)

    if type_traitement:
        sites = sites.filter(type_traitement=type_traitement)

    if region:
        sites = sites.filter(region=region)

    # Statistiques globales
    from django.utils import timezone
    total_sites = sites.count()
    stats = {
        'total': total_sites,
        'operationnels': sites.filter(statut__in=['livre', 'receptionne']).count(),
        'en_cours': sites.filter(statut__in=['en_execution', 'mise_en_service']).count(),
        'problemes': sites.filter(statut='bloque').count(),
        'mise_en_service': sites.filter(
            mise_en_eau__isnull=False,
            mise_en_eau__lte=timezone.now().date()
        ).count(),
    }

    # Statistiques par région
    stats_regions = sites.values('region').annotate(
        total=Count('id'),
        operationnels=Count('id', filter=Q(statut__in=['livre', 'receptionne'])),
        en_cours=Count('id', filter=Q(statut__in=['en_execution', 'mise_en_service'])),
    ).order_by('-total')

    # Données pour les filtres
    regions = Site.objects.values_list('region', flat=True).distinct().order_by('region')

    context = {
        'total_sites': total_sites,
        'stats': stats,
        'stats_regions': stats_regions,
        'regions': regions,
        'current_filters': {
            'statut': statut,
            'type': type_traitement,
            'region': region,
        }
    }

    return render(request, 'maps/map_view.html', context)


@login_required
@require_http_methods(["GET"])
def sites_geojson(request):
    """
    API pour récupérer les sites au format GeoJSON
    """
    # Filtres
    statut = request.GET.get('statut', '')
    type_traitement = request.GET.get('type', '')
    region = request.GET.get('region', '')

    # Sites avec coordonnées GPS
    sites = Site.objects.filter(
        latitude__isnull=False,
        longitude__isnull=False
    ).select_related('responsable_site')

    # Appliquer les filtres
    if statut:
        sites = sites.filter(statut=statut)

    if type_traitement:
        sites = sites.filter(type_traitement=type_traitement)

    if region:
        sites = sites.filter(region=region)

    # Construire le GeoJSON
    features = []
    for site in sites:
        # Couleur selon le statut
        color = get_status_color(site.statut)

        # Icône selon le type
        icon = 'tint' if site.type_traitement == 'dessalement' else 'filter'

        feature = {
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [float(site.longitude), float(site.latitude)]
            },
            "properties": {
                "id": site.id,
                "code": site.code_station,
                "nom": site.libelle,
                "type": site.type_de_traitement,
                "type_display": site.get_type_de_traitement_display(),
                "statut": site.statut,
                "statut_display": site.get_statut_display(),
                "avancement": site.avancement,
                "budget": str(site.budget_previsionnel),
                "capacite": str(site.capacite_en_lps),
                "region": site.region,
                "province": site.province,
                "responsable": site.responsable_site.get_full_name() if site.responsable_site else '',
                "date_debut": site.date_debut_contractuelle.isoformat() if site.date_debut_contractuelle else None,
                "date_fin": site.date_fin_contractuelle.isoformat() if site.date_fin_contractuelle else None,
                "color": color,
                "icon": icon,
                "url": f"/sites/{site.id}/",
                "created_at": site.created_at.isoformat(),
                "updated_at": site.updated_at.isoformat(),
            }
        }
        features.append(feature)

    geojson = {
        "type": "FeatureCollection",
        "features": features,
        "metadata": {
            "count": len(features),
            "generated_at": timezone.now().isoformat(),
            "filters": {
                "statut": statut,
                "type": type_traitement,
                "region": region,
            }
        }
    }

    return JsonResponse(geojson)


def get_status_color(statut):
    """
    Retourne la couleur hexadécimale selon le statut
    """
    colors = {
        'livre': '#10b981',  # Vert
        'receptionne': '#059669',  # Vert foncé
        'mise_en_service': '#8b5cf6',  # Violet
        'en_execution': '#3b82f6',  # Bleu
        'en_preparation': '#f59e0b',  # Orange
        'bloque': '#ef4444',  # Rouge
        'non_lance': '#6b7280',  # Gris
    }
    return colors.get(statut, '#6b7280')

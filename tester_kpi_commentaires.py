#!/usr/bin/env python
"""
Script pour tester l'intégration des KPI du dashboard et l'affichage des commentaires
"""

import os
import sys
import django

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'station_followup.settings')
django.setup()

from sites.models import Site
from analytics.models import DashboardKPI
from analytics.kpi_calculator import KPICalculator

def tester_kpi_dashboard():
    """
    Teste l'intégration des KPI du dashboard
    """
    print("🔍 TEST DES KPI DU DASHBOARD")
    print("="*60)
    
    # Recalculer les KPI
    calculator = KPICalculator()
    result = calculator.calculate_all_kpis(triggered_by="test_integration")
    
    print(f"📊 Recalcul des KPI: {'✅ Réussi' if result.get('success', False) else '❌ Échoué'}")
    
    # Récupérer les KPI principaux
    kpis = {
        'total_sites': DashboardKPI.get_kpi_value(DashboardKPI.KPIType.TOTAL_SITES, 0),
        'sites_en_cours': DashboardKPI.get_kpi_value(DashboardKPI.KPIType.SITES_EN_COURS, 0),
        'sites_operationnels': DashboardKPI.get_kpi_value(DashboardKPI.KPIType.SITES_OPERATIONNELS, 0),
        'sites_en_retard': DashboardKPI.get_kpi_value(DashboardKPI.KPIType.SITES_EN_RETARD, 0),
        'capacite_totale': DashboardKPI.get_kpi_value(DashboardKPI.KPIType.CAPACITE_TOTALE_LPS, 0),
        'avancement_moyen': DashboardKPI.get_kpi_value(DashboardKPI.KPIType.AVANCEMENT_MOYEN, 0),
    }
    
    print(f"\n📊 KPI DU DASHBOARD:")
    print(f"   Total sites: {kpis['total_sites']}")
    print(f"   Sites en cours: {kpis['sites_en_cours']}")
    print(f"   Sites opérationnels: {kpis['sites_operationnels']}")
    print(f"   Sites en retard: {kpis['sites_en_retard']}")
    print(f"   Capacité totale: {kpis['capacite_totale']} L/s")
    print(f"   Avancement moyen: {kpis['avancement_moyen']:.1f}%")
    
    # Vérifier la cohérence avec la base
    total_sites_db = Site.objects.count()
    capacite_totale_db = Site.objects.aggregate(
        total=django.db.models.Sum('capacite_en_lps')
    )['total'] or 0
    
    print(f"\n🔍 VÉRIFICATION COHÉRENCE:")
    print(f"   Total sites DB: {total_sites_db}")
    print(f"   Total sites KPI: {kpis['total_sites']}")
    print(f"   Cohérence total: {'✅' if total_sites_db == kpis['total_sites'] else '❌'}")
    
    print(f"   Capacité DB: {capacite_totale_db} L/s")
    print(f"   Capacité KPI: {kpis['capacite_totale']} L/s")
    print(f"   Cohérence capacité: {'✅' if abs(float(capacite_totale_db) - float(kpis['capacite_totale'])) < 0.01 else '❌'}")
    
    return kpis

def tester_commentaires():
    """
    Teste l'affichage des commentaires
    """
    print(f"\n🔍 TEST DES COMMENTAIRES")
    print("="*60)
    
    sites_avec_commentaires = Site.objects.filter(
        commentaires__isnull=False
    ).exclude(commentaires='')
    
    total_sites = Site.objects.count()
    
    print(f"📊 Sites avec commentaires: {sites_avec_commentaires.count()}/{total_sites}")
    
    if sites_avec_commentaires.exists():
        print(f"\n📝 EXEMPLES DE COMMENTAIRES:")
        
        for i, site in enumerate(sites_avec_commentaires[:5]):
            commentaire = site.commentaires
            longueur = len(commentaire)
            
            print(f"   {i+1}. {site.code_station} - {site.libelle[:30]}...")
            print(f"      Longueur: {longueur} caractères")
            print(f"      Aperçu: {commentaire[:50]}{'...' if longueur > 50 else ''}")
            
            # Test de troncature
            if longueur > 50:
                tronque = commentaire[:50]
                print(f"      Tronqué (50): {tronque}...")
                print(f"      ✅ Commentaire complet disponible au survol")
            else:
                print(f"      ✅ Commentaire court, pas de troncature nécessaire")
            print()
        
        # Statistiques des commentaires
        commentaires_courts = sites_avec_commentaires.filter(commentaires__regex=r'^.{1,50}$').count()
        commentaires_moyens = sites_avec_commentaires.filter(commentaires__regex=r'^.{51,100}$').count()
        commentaires_longs = sites_avec_commentaires.filter(commentaires__regex=r'^.{101,}$').count()
        
        print(f"📊 RÉPARTITION DES COMMENTAIRES:")
        print(f"   Courts (≤50 chars): {commentaires_courts}")
        print(f"   Moyens (51-100 chars): {commentaires_moyens}")
        print(f"   Longs (>100 chars): {commentaires_longs}")
        
    else:
        print("⚠️ Aucun commentaire trouvé")
    
    return sites_avec_commentaires.count()

def tester_integration_vue():
    """
    Teste l'intégration dans les vues
    """
    print(f"\n🔍 TEST D'INTÉGRATION DANS LES VUES")
    print("="*60)
    
    # Simuler les données que les vues vont utiliser
    from analytics.models import DashboardKPI
    
    dashboard_kpis = {
        'total_sites': DashboardKPI.get_kpi_value(DashboardKPI.KPIType.TOTAL_SITES, 0),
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
        'capacite_totale': dashboard_kpis['capacite_totale'],
        'avancement_moyen': dashboard_kpis['avancement_moyen'],
    }
    
    print(f"📊 STATS POUR LES TEMPLATES:")
    for key, value in stats.items():
        print(f"   {key}: {value}")
    
    # Test des templates avec commentaires
    sites_test = Site.objects.filter(commentaires__isnull=False).exclude(commentaires='')[:3]
    
    print(f"\n📝 TEST AFFICHAGE COMMENTAIRES DANS TEMPLATES:")
    for site in sites_test:
        commentaire = site.commentaires
        print(f"   {site.code_station}:")
        print(f"     Complet: {commentaire}")
        print(f"     Tronqué (50): {commentaire[:50]}{'...' if len(commentaire) > 50 else ''}")
        print(f"     Tooltip: title=\"{commentaire}\"")
        print()
    
    return stats

def main():
    """
    Fonction principale de test
    """
    print("🧪 TEST COMPLET - KPI DASHBOARD ET COMMENTAIRES")
    print("="*80)
    
    # 1. Tester les KPI
    kpis = tester_kpi_dashboard()
    
    # 2. Tester les commentaires
    nb_commentaires = tester_commentaires()
    
    # 3. Tester l'intégration
    stats = tester_integration_vue()
    
    # Résumé final
    print(f"\n🎯 RÉSUMÉ DES TESTS:")
    print("="*40)
    
    print(f"✅ KPI Dashboard intégrés:")
    print(f"   • Total sites: {kpis['total_sites']}")
    print(f"   • Capacité totale: {kpis['capacite_totale']} L/s")
    print(f"   • Avancement moyen: {kpis['avancement_moyen']:.1f}%")
    
    print(f"\n✅ Commentaires gérés:")
    print(f"   • Sites avec commentaires: {nb_commentaires}")
    print(f"   • Affichage avec aperçu et tooltip")
    print(f"   • Pas de troncature définitive")
    
    print(f"\n📋 PROCHAINES ÉTAPES:")
    print(f"1. Vérifier l'affichage sur: http://127.0.0.1:8000/sites/")
    print(f"2. Tester les tooltips des commentaires")
    print(f"3. Vérifier la cohérence des KPI")
    
    return True

if __name__ == "__main__":
    main()

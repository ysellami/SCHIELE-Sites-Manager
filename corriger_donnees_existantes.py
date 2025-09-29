#!/usr/bin/env python
"""
Script de correction des données existantes en base
Corrige les statuts et capacités mal importés
"""

import os
import sys
import django

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'station_followup.settings')
django.setup()

from sites.models import Site
from analytics.kpi_calculator import KPICalculator
from decimal import Decimal
import pandas as pd

# Mapping standardisé des statuts
STATUT_MAPPING_STANDARD = {
    'MEE': 'mise_en_eau',
    'Livré': 'livre',
    'Non Défini': 'en_preparation',
    'Non Entamé': 'non_lance',
    'Ressources Validées': 'en_preparation',
    'Ressources à valider': 'en_preparation',
    'MES': 'mise_en_service',
    'RP en Cours': 'en_execution',
    'RP': 'receptionne',
}

def corriger_statuts_existants():
    """
    Corrige les statuts des sites existants
    """
    print("🔧 CORRECTION DES STATUTS EXISTANTS")
    print("="*50)
    
    sites = Site.objects.all()
    total_sites = sites.count()
    
    if total_sites == 0:
        print("❌ Aucun site en base")
        return False
    
    print(f"📊 Correction sur {total_sites} sites")
    
    # Analyser les statuts actuels
    statuts_avant = {}
    for site in sites:
        statuts_avant[site.statut] = statuts_avant.get(site.statut, 0) + 1
    
    print(f"\n📋 STATUTS AVANT CORRECTION:")
    for statut, count in statuts_avant.items():
        print(f"   '{statut}': {count} sites")
    
    # Corriger les statuts
    sites_corriges = 0
    for site in sites:
        ancien_statut = site.statut
        
        # Essayer le mapping exact
        nouveau_statut = STATUT_MAPPING_STANDARD.get(ancien_statut)
        
        # Si pas trouvé, essayer case insensitive
        if not nouveau_statut:
            nouveau_statut = STATUT_MAPPING_STANDARD.get(ancien_statut.lower())
        
        # Si toujours pas trouvé, vérifier si c'est déjà un statut Django valide
        if not nouveau_statut:
            statuts_django_valides = [choice[0] for choice in Site.Statut.choices]
            if ancien_statut in statuts_django_valides:
                nouveau_statut = ancien_statut
            else:
                nouveau_statut = 'en_preparation'  # Statut par défaut
        
        if nouveau_statut != ancien_statut:
            site.statut = nouveau_statut
            site.save()
            sites_corriges += 1
    
    print(f"\n✅ Sites corrigés: {sites_corriges}")
    
    # Analyser les statuts après correction
    statuts_apres = {}
    for site in Site.objects.all():
        statuts_apres[site.statut] = statuts_apres.get(site.statut, 0) + 1
    
    print(f"\n📋 STATUTS APRÈS CORRECTION:")
    for statut, count in statuts_apres.items():
        statut_label = dict(Site.Statut.choices).get(statut, statut)
        print(f"   {statut_label}: {count} sites")
    
    return sites_corriges > 0

def corriger_capacites_existantes():
    """
    Corrige les capacités des sites existants en rechargeant depuis Excel
    """
    print(f"\n⚡ CORRECTION DES CAPACITÉS EXISTANTES")
    print("="*50)
    
    excel_file = "import2-26Sept-2025 Clean.xlsx"
    
    if not os.path.exists(excel_file):
        print(f"❌ Fichier Excel non trouvé: {excel_file}")
        return False
    
    # Charger le fichier Excel
    df = pd.read_excel(excel_file)
    print(f"📊 Fichier Excel chargé: {len(df)} lignes")
    
    # Vérifier la colonne capacité
    if 'Capacité_en_l/s' not in df.columns:
        print("❌ Colonne 'Capacité_en_l/s' non trouvée dans Excel")
        return False
    
    capacites_non_nulles = df['Capacité_en_l/s'].notna().sum()
    print(f"📊 Capacités dans Excel: {capacites_non_nulles}/{len(df)} ({capacites_non_nulles/len(df)*100:.1f}%)")
    
    if capacites_non_nulles == 0:
        print("❌ Aucune capacité trouvée dans Excel")
        return False
    
    # Corriger les capacités site par site
    sites_corriges = 0
    
    for index, row in df.iterrows():
        code_station = row.get('code_station')
        capacite_excel = row.get('Capacité_en_l/s')
        
        if pd.notna(code_station) and pd.notna(capacite_excel):
            try:
                site = Site.objects.get(code_station=code_station)
                capacite_decimal = Decimal(str(capacite_excel))
                
                if site.capacite_en_lps != capacite_decimal:
                    site.capacite_en_lps = capacite_decimal
                    site.save()
                    sites_corriges += 1
                    
            except Site.DoesNotExist:
                print(f"⚠️ Site non trouvé: {code_station}")
            except (ValueError, TypeError) as e:
                print(f"⚠️ Erreur capacité pour {code_station}: {e}")
    
    print(f"✅ Capacités corrigées: {sites_corriges} sites")
    
    # Vérifier le résultat
    sites_avec_capacite = Site.objects.filter(capacite_en_lps__gt=0).count()
    capacite_totale = Site.objects.aggregate(total=models.Sum('capacite_en_lps'))['total'] or Decimal('0')
    
    print(f"📊 Résultat: {sites_avec_capacite} sites avec capacité")
    print(f"⚡ Capacité totale: {capacite_totale} L/s")
    
    return sites_corriges > 0

def recalculer_kpi_complets():
    """
    Recalcule tous les KPI après corrections
    """
    print(f"\n📊 RECALCUL COMPLET DES KPI")
    print("="*40)
    
    calculator = KPICalculator()
    result = calculator.calculate_all_kpis(triggered_by="correction_donnees_existantes")
    
    print(f"✅ KPI recalculés: {result.get('success_count', 0)}")
    if result.get('errors'):
        print(f"⚠️ Erreurs: {len(result['errors'])}")
        for error in result['errors'][:3]:
            print(f"   - {error}")
    
    return result.get('success_count', 0) > 0

def valider_corrections():
    """
    Valide que les corrections ont été appliquées
    """
    print(f"\n✅ VALIDATION DES CORRECTIONS")
    print("="*40)
    
    sites = Site.objects.all()
    total_sites = sites.count()
    
    # Validation des statuts
    statuts_invalides = 0
    statuts_valides = [choice[0] for choice in Site.Statut.choices]
    
    for site in sites:
        if site.statut not in statuts_valides:
            statuts_invalides += 1
    
    print(f"📋 Statuts:")
    print(f"   Statuts valides: {total_sites - statuts_invalides}/{total_sites}")
    print(f"   Statuts invalides: {statuts_invalides}")
    
    # Validation des capacités
    sites_avec_capacite = sites.filter(capacite_en_lps__gt=0).count()
    capacite_totale = sites.aggregate(total=models.Sum('capacite_en_lps'))['total'] or Decimal('0')
    
    print(f"⚡ Capacités:")
    print(f"   Sites avec capacité: {sites_avec_capacite}/{total_sites} ({sites_avec_capacite/total_sites*100:.1f}%)")
    print(f"   Capacité totale: {capacite_totale} L/s")
    
    # Validation des regroupements
    statuts_counts = sites.values('statut').annotate(count=models.Count('id'))
    statuts_dict = {item['statut']: item['count'] for item in statuts_counts}
    
    sites_en_cours = (
        statuts_dict.get('en_execution', 0) +
        statuts_dict.get('mise_en_service', 0) +
        statuts_dict.get('mise_en_eau', 0)
    )
    
    sites_operationnels = (
        statuts_dict.get('livre', 0) +
        statuts_dict.get('receptionne', 0)
    )
    
    print(f"🎯 Regroupements:")
    print(f"   Sites en cours: {sites_en_cours}")
    print(f"   Sites opérationnels: {sites_operationnels}")
    
    return statuts_invalides == 0 and sites_avec_capacite > 0

def main():
    """
    Fonction principale de correction
    """
    print("🔧 CORRECTION DES DONNÉES EXISTANTES")
    print("="*80)
    
    resultats = {
        'statuts_corriges': False,
        'capacites_corrigees': False,
        'kpi_recalcules': False,
        'validation_ok': False
    }
    
    # 1. Corriger les statuts
    resultats['statuts_corriges'] = corriger_statuts_existants()
    
    # 2. Corriger les capacités
    resultats['capacites_corrigees'] = corriger_capacites_existantes()
    
    # 3. Recalculer les KPI
    resultats['kpi_recalcules'] = recalculer_kpi_complets()
    
    # 4. Valider les corrections
    resultats['validation_ok'] = valider_corrections()
    
    # Conclusion
    print(f"\n🎯 RÉSULTATS DES CORRECTIONS:")
    print("="*40)
    
    corrections_reussies = sum(resultats.values())
    total_corrections = len(resultats)
    
    for correction, resultat in resultats.items():
        status = "✅" if resultat else "❌"
        print(f"   {status} {correction.replace('_', ' ').title()}")
    
    print(f"\n📊 Score: {corrections_reussies}/{total_corrections}")
    
    if corrections_reussies == total_corrections:
        print("🎉 TOUTES LES CORRECTIONS APPLIQUÉES AVEC SUCCÈS !")
        print("✅ Statuts harmonisés")
        print("✅ Capacités corrigées")
        print("✅ KPI recalculés")
        print("✅ Système validé")
    else:
        print("⚠️ Certaines corrections ont échoué")
        print("📋 Vérifiez les détails ci-dessus")
    
    return corrections_reussies == total_corrections

if __name__ == "__main__":
    from django.db import models
    main()

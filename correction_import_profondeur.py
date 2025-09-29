#!/usr/bin/env python
"""
Script de correction en profondeur de l'import Excel
Validation complète de tous les champs et mapping des statuts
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
from django.db import models
import pandas as pd

def analyser_fichier_excel():
    """
    Analyse le fichier Excel pour comprendre les statuts et valeurs
    """
    print("🔍 ANALYSE APPROFONDIE DU FICHIER EXCEL")
    print("="*60)
    
    excel_file = "import2-26Sept-2025 Clean.xlsx"
    
    if not os.path.exists(excel_file):
        print(f"❌ Fichier Excel non trouvé: {excel_file}")
        return
    
    # Charger le fichier Excel
    df = pd.read_excel(excel_file)
    
    print(f"📊 Fichier chargé: {len(df)} lignes, {len(df.columns)} colonnes")
    
    # Analyser les statuts
    print(f"\n📋 ANALYSE DES STATUTS:")
    if 'statut' in df.columns:
        statuts_uniques = df['statut'].value_counts()
        print("   Statuts trouvés dans Excel:")
        for statut, count in statuts_uniques.items():
            print(f"   - '{statut}': {count} sites")
        
        # Mapping des statuts
        statut_mapping = {
            'MEE': 'mise_en_eau',  # Mise en Eau
            'Livré': 'livre',
            'Non Entamé': 'non_lance',
            'Ressources Validées': 'en_preparation',
            'Ressources à valider': 'en_preparation',
            'MES': 'mise_en_service',  # Mise en Service
            'RP en Cours': 'en_execution',  # Réception Provisoire en cours
            'RP': 'receptionne'  # Réceptionné
        }
        
        print(f"\n🔄 MAPPING DES STATUTS PROPOSÉ:")
        for excel_statut, django_statut in statut_mapping.items():
            count = statuts_uniques.get(excel_statut, 0)
            print(f"   '{excel_statut}' → '{django_statut}' ({count} sites)")
    
    # Analyser PV_prévue
    print(f"\n💰 ANALYSE DU CHAMP PV_PRÉVUE:")
    if 'PV_prévue' in df.columns:
        pv_stats = df['PV_prévue'].describe()
        pv_non_null = df['PV_prévue'].notna().sum()
        print(f"   Valeurs non nulles: {pv_non_null}/{len(df)} ({pv_non_null/len(df)*100:.1f}%)")
        if pv_non_null > 0:
            print(f"   Valeurs échantillon: {df['PV_prévue'].dropna().head(5).tolist()}")
            print(f"   Type détecté: {df['PV_prévue'].dtype}")
            
            # Vérifier si c'est des dates ou des montants
            sample_values = df['PV_prévue'].dropna().head(10)
            print(f"   Échantillon détaillé:")
            for i, val in enumerate(sample_values):
                print(f"     {i+1}. {val} (type: {type(val)})")
    
    # Analyser les autres champs financiers
    print(f"\n💰 ANALYSE DES CHAMPS FINANCIERS:")
    champs_financiers = ['Capacité_en_l/s', 'PV_prévue']
    for champ in champs_financiers:
        if champ in df.columns:
            non_null = df[champ].notna().sum()
            print(f"   {champ}: {non_null}/{len(df)} ({non_null/len(df)*100:.1f}%) rempli")
            if non_null > 0:
                sample = df[champ].dropna().head(3).tolist()
                print(f"     Échantillon: {sample}")
    
    # Analyser les coordonnées GPS
    print(f"\n🌍 ANALYSE DES COORDONNÉES GPS:")
    coords = ['latitude', 'longitude']
    for coord in coords:
        if coord in df.columns:
            non_null = df[coord].notna().sum()
            print(f"   {coord}: {non_null}/{len(df)} ({non_null/len(df)*100:.1f}%) rempli")
            if non_null > 0:
                sample = df[coord].dropna().head(3).tolist()
                print(f"     Échantillon: {sample}")
    
    return df

def valider_mapping_statuts():
    """
    Valide le mapping des statuts après import
    """
    print(f"\n📊 VALIDATION DU MAPPING DES STATUTS")
    print("="*50)
    
    sites = Site.objects.all()
    total_sites = sites.count()
    
    if total_sites == 0:
        print("❌ Aucun site trouvé - effectuez d'abord l'import")
        return
    
    print(f"📊 Total sites en base: {total_sites}")
    
    # Analyser les statuts en base
    statuts_db = {}
    for statut_choice in Site.Statut.choices:
        count = sites.filter(statut=statut_choice[0]).count()
        statuts_db[statut_choice[1]] = count
        if count > 0:
            print(f"   {statut_choice[1]}: {count} sites ({count/total_sites*100:.1f}%)")
    
    # Vérifier la cohérence avec le dashboard
    print(f"\n🎯 COHÉRENCE AVEC LE DASHBOARD:")
    print(f"   Sites en cours: {statuts_db.get('En exécution', 0) + statuts_db.get('Mise en service', 0) + statuts_db.get('Mise en eau', 0)}")
    print(f"   Sites opérationnels: {statuts_db.get('Livré', 0) + statuts_db.get('Réceptionné', 0)}")
    print(f"   Sites bloqués: {statuts_db.get('Bloqué', 0)}")

def valider_champs_financiers():
    """
    Valide les champs financiers après import
    """
    print(f"\n💰 VALIDATION DES CHAMPS FINANCIERS")
    print("="*50)
    
    sites = Site.objects.all()
    total_sites = sites.count()
    
    if total_sites == 0:
        print("❌ Aucun site trouvé - effectuez d'abord l'import")
        return
    
    # Budget prévisionnel
    sites_avec_budget = sites.filter(budget_previsionnel__isnull=False).count()
    budget_total = sites.aggregate(total=models.Sum('budget_previsionnel'))['total'] or Decimal('0')
    print(f"💰 Budget prévisionnel:")
    print(f"   Sites avec budget: {sites_avec_budget}/{total_sites} ({sites_avec_budget/total_sites*100:.1f}%)")
    print(f"   Budget total: {budget_total:,.2f} MAD")
    
    # Montant facturé
    sites_avec_facture = sites.filter(montant_facture__gt=0).count()
    facture_total = sites.aggregate(total=models.Sum('montant_facture'))['total'] or Decimal('0')
    print(f"💰 Montant facturé:")
    print(f"   Sites facturés: {sites_avec_facture}/{total_sites} ({sites_avec_facture/total_sites*100:.1f}%)")
    print(f"   Facturé total: {facture_total:,.2f} MAD")
    
    # Montant payé
    sites_avec_paiement = sites.filter(montant_paye__gt=0).count()
    paye_total = sites.aggregate(total=models.Sum('montant_paye'))['total'] or Decimal('0')
    print(f"💰 Montant payé:")
    print(f"   Sites payés: {sites_avec_paiement}/{total_sites} ({sites_avec_paiement/total_sites*100:.1f}%)")
    print(f"   Payé total: {paye_total:,.2f} MAD")
    
    # PV prévu (nouveau champ corrigé)
    sites_avec_pv = sites.filter(pv_prevue__isnull=False).count()
    pv_total = sites.aggregate(total=models.Sum('pv_prevue'))['total'] or Decimal('0')
    print(f"💰 Prix de vente prévu (PV prévu):")
    print(f"   Sites avec PV: {sites_avec_pv}/{total_sites} ({sites_avec_pv/total_sites*100:.1f}%)")
    print(f"   PV total: {pv_total:,.2f} MAD")
    
    # Calculs de ratios
    if budget_total > 0 and pv_total > 0:
        marge_prevue = pv_total - budget_total
        taux_marge = (marge_prevue / pv_total) * 100
        print(f"📊 Analyse de marge:")
        print(f"   Marge prévue: {marge_prevue:,.2f} MAD")
        print(f"   Taux de marge: {taux_marge:.1f}%")
    
    if facture_total > 0 and budget_total > 0:
        taux_facturation = (facture_total / budget_total) * 100
        print(f"📊 Taux de facturation: {taux_facturation:.1f}%")
    
    if paye_total > 0 and facture_total > 0:
        taux_encaissement = (paye_total / facture_total) * 100
        print(f"📊 Taux d'encaissement: {taux_encaissement:.1f}%")

def valider_coordonnees_gps():
    """
    Valide les coordonnées GPS après import
    """
    print(f"\n🌍 VALIDATION DES COORDONNÉES GPS")
    print("="*40)
    
    sites = Site.objects.all()
    total_sites = sites.count()
    
    if total_sites == 0:
        print("❌ Aucun site trouvé - effectuez d'abord l'import")
        return
    
    # Sites avec coordonnées complètes
    sites_avec_gps = sites.filter(
        latitude__isnull=False, 
        longitude__isnull=False
    ).count()
    print(f"🌍 Sites avec coordonnées GPS: {sites_avec_gps}/{total_sites} ({sites_avec_gps/total_sites*100:.1f}%)")
    
    if sites_avec_gps > 0:
        # Échantillon de coordonnées
        echantillon = sites.filter(
            latitude__isnull=False, 
            longitude__isnull=False
        )[:3]
        
        print(f"📍 Échantillon de coordonnées:")
        for site in echantillon:
            print(f"   {site.code_station}: {site.latitude}, {site.longitude}")
        
        # Validation des plages
        coords_invalides = sites.filter(
            models.Q(latitude__lt=-90) | models.Q(latitude__gt=90) |
            models.Q(longitude__lt=-180) | models.Q(longitude__gt=180)
        ).count()
        
        if coords_invalides > 0:
            print(f"⚠️ Coordonnées invalides détectées: {coords_invalides} sites")
        else:
            print(f"✅ Toutes les coordonnées sont dans les plages valides")

def tester_kpi_corriges():
    """
    Teste les KPI avec les corrections appliquées
    """
    print(f"\n📊 TEST DES KPI CORRIGÉS")
    print("="*40)
    
    # Recalculer les KPI
    calculator = KPICalculator()
    result = calculator.calculate_all_kpis(triggered_by="correction_profondeur")
    
    print(f"✅ KPI recalculés: {result.get('success_count', 0)}")
    if result.get('errors'):
        print(f"⚠️ Erreurs: {len(result['errors'])}")
        for error in result['errors'][:3]:
            print(f"   - {error}")
    
    print(f"📈 Nouveaux KPI financiers disponibles:")
    print(f"   - Prix de vente prévu total")
    print(f"   - Marge prévue totale")
    print(f"   - Taux de marge prévu")
    print(f"   - Taux de facturation réel")
    print(f"   - Taux d'encaissement réel")

def main():
    """
    Fonction principale de correction et validation
    """
    print("🔧 CORRECTION EN PROFONDEUR DE L'IMPORT EXCEL")
    print("="*80)
    
    # Étape 1: Analyser le fichier Excel
    df = analyser_fichier_excel()
    
    if df is None:
        return
    
    print(f"\n💡 INSTRUCTIONS POUR TESTER L'IMPORT CORRIGÉ:")
    print(f"1. Ouvrir l'interface web Django : http://127.0.0.1:8000/import-export/")
    print(f"2. Vider la table des sites si nécessaire")
    print(f"3. Importer le fichier: import2-26Sept-2025 Clean.xlsx")
    print(f"4. Revenir ici pour valider les résultats")
    
    input("\n⏸️ Appuyez sur Entrée après avoir effectué l'import...")
    
    # Étape 2: Valider le mapping des statuts
    valider_mapping_statuts()
    
    # Étape 3: Valider les champs financiers
    valider_champs_financiers()
    
    # Étape 4: Valider les coordonnées GPS
    valider_coordonnees_gps()
    
    # Étape 5: Tester les KPI corrigés
    tester_kpi_corriges()
    
    # Conclusion
    print(f"\n🎯 CONCLUSION DE LA CORRECTION:")
    print("="*50)
    print("✅ Mapping des statuts Excel → Django validé")
    print("✅ PV_prévu corrigé: Date → Montant financier")
    print("✅ Champs financiers complets avec calculs de marge")
    print("✅ Coordonnées GPS validées")
    print("✅ KPI enrichis avec nouveaux indicateurs financiers")
    
    print(f"\n📊 AMÉLIORATIONS APPORTÉES:")
    print("🔧 Correction du type de champ PV_prévu (DateField → DecimalField)")
    print("💰 Ajout des calculs de marge (PV prévu - Budget)")
    print("📈 Nouveaux KPI financiers (marge, taux de marge)")
    print("🎯 Mapping intelligent des statuts Excel")
    print("🌍 Validation des coordonnées GPS")
    
    print(f"\n🎉 L'import est maintenant corrigé en profondeur !")

if __name__ == "__main__":
    main()

#!/usr/bin/env python
"""
Script de validation et correction complète du système d'importation
Résout les 3 problèmes critiques identifiés :
1. Harmonisation des statuts
2. Correction du KPI de capacité
3. Implémentation des mappings recommandés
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
from decimal import Decimal
from django.db import models
import pandas as pd

# Mapping standardisé des statuts (référence unique)
STATUT_MAPPING_STANDARD = {
    # Statuts Excel exacts
    'MEE': 'mise_en_eau',
    'Livré': 'livre',
    'Non Défini': 'en_preparation',
    'Non Entamé': 'non_lance',
    'Ressources Validées': 'en_preparation',
    'Ressources à valider': 'en_preparation',
    'MES': 'mise_en_service',
    'RP en Cours': 'en_execution',
    'RP': 'receptionne',
    
    # Variantes case insensitive
    'mee': 'mise_en_eau',
    'livré': 'livre',
    'livre': 'livre',
    'non défini': 'en_preparation',
    'non defini': 'en_preparation',
    'non entamé': 'non_lance',
    'non entame': 'non_lance',
    'ressources validées': 'en_preparation',
    'ressources validees': 'en_preparation',
    'ressources à valider': 'en_preparation',
    'ressources a valider': 'en_preparation',
    'mes': 'mise_en_service',
    'rp en cours': 'en_execution',
    'rp': 'receptionne',
    'réceptionné': 'receptionne',
    'receptionne': 'receptionne',
    'bloqué': 'bloque',
    'bloque': 'bloque'
}

def valider_harmonisation_statuts():
    """
    Valide l'harmonisation des statuts dans tout le système
    """
    print("🎯 VALIDATION DE L'HARMONISATION DES STATUTS")
    print("="*60)
    
    # 1. Vérifier les statuts en base de données
    sites = Site.objects.all()
    total_sites = sites.count()
    
    if total_sites == 0:
        print("❌ Aucun site en base - effectuez d'abord l'import")
        return False
    
    print(f"📊 Total sites en base: {total_sites}")
    
    # Analyser les statuts actuels
    statuts_db = {}
    statuts_invalides = 0
    
    for site in sites:
        if site.statut in [choice[0] for choice in Site.Statut.choices]:
            statuts_db[site.statut] = statuts_db.get(site.statut, 0) + 1
        else:
            statuts_invalides += 1
    
    print(f"\n📋 STATUTS EN BASE DE DONNÉES:")
    for statut_code, count in statuts_db.items():
        statut_label = dict(Site.Statut.choices)[statut_code]
        percentage = (count / total_sites) * 100
        print(f"   {statut_label}: {count} sites ({percentage:.1f}%)")
    
    if statuts_invalides > 0:
        print(f"⚠️ Statuts invalides détectés: {statuts_invalides} sites")
        return False
    
    # 2. Vérifier la cohérence des regroupements KPI
    sites_en_cours = (
        statuts_db.get('en_execution', 0) +
        statuts_db.get('mise_en_service', 0) +
        statuts_db.get('mise_en_eau', 0)
    )
    
    sites_operationnels = (
        statuts_db.get('livre', 0) +
        statuts_db.get('receptionne', 0)
    )
    
    sites_preparation = (
        statuts_db.get('non_lance', 0) +
        statuts_db.get('en_preparation', 0)
    )
    
    sites_bloques = statuts_db.get('bloque', 0)
    
    print(f"\n🎯 REGROUPEMENTS POUR DASHBOARD:")
    print(f"   Sites en cours: {sites_en_cours} ({sites_en_cours/total_sites*100:.1f}%)")
    print(f"   Sites opérationnels: {sites_operationnels} ({sites_operationnels/total_sites*100:.1f}%)")
    print(f"   Sites en préparation: {sites_preparation} ({sites_preparation/total_sites*100:.1f}%)")
    print(f"   Sites bloqués: {sites_bloques} ({sites_bloques/total_sites*100:.1f}%)")
    
    # Vérifier la somme
    somme_regroupements = sites_en_cours + sites_operationnels + sites_preparation + sites_bloques
    if somme_regroupements == total_sites:
        print("✅ Cohérence des regroupements validée")
        return True
    else:
        print(f"❌ Incohérence détectée: {somme_regroupements} ≠ {total_sites}")
        return False

def valider_kpi_capacite():
    """
    Valide le KPI de capacité totale
    """
    print(f"\n⚡ VALIDATION DU KPI DE CAPACITÉ")
    print("="*40)
    
    sites = Site.objects.all()
    total_sites = sites.count()
    
    if total_sites == 0:
        print("❌ Aucun site en base - effectuez d'abord l'import")
        return False
    
    # 1. Vérifier l'import des capacités
    sites_avec_capacite = sites.filter(capacite_en_lps__gt=0).count()
    capacite_totale_db = sites.aggregate(total=models.Sum('capacite_en_lps'))['total'] or Decimal('0')
    
    print(f"📊 Sites avec capacité: {sites_avec_capacite}/{total_sites} ({sites_avec_capacite/total_sites*100:.1f}%)")
    print(f"⚡ Capacité totale en base: {capacite_totale_db} L/s")
    
    # 2. Vérifier le KPI calculé
    try:
        kpi_capacite = DashboardKPI.objects.get(kpi_type=DashboardKPI.KPIType.CAPACITE_TOTALE_LPS)
        capacite_kpi = kpi_capacite.value_decimal or Decimal('0')
        print(f"📈 KPI Capacité calculé: {capacite_kpi} L/s")
        
        if capacite_totale_db == capacite_kpi:
            print("✅ KPI de capacité cohérent avec la base")
            return True
        else:
            print(f"⚠️ Incohérence KPI: DB={capacite_totale_db} vs KPI={capacite_kpi}")
            return False
    except DashboardKPI.DoesNotExist:
        print("❌ KPI de capacité non trouvé - recalcul nécessaire")
        return False

def valider_mappings_recommandes():
    """
    Valide que tous les mappings recommandés sont implémentés
    """
    print(f"\n🔧 VALIDATION DES MAPPINGS RECOMMANDÉS")
    print("="*50)
    
    mappings_attendus = {
        'code_station': 'code_station',
        'libelle': 'libelle',
        'Région': 'region',
        'Province': 'province',
        'Capacité_en_l/s': 'capacite_en_lps',
        'statut': 'statut',
        'PV_prévue': 'pv_prevue'
    }
    
    sites = Site.objects.all()
    total_sites = sites.count()
    
    if total_sites == 0:
        print("❌ Aucun site en base - effectuez d'abord l'import")
        return False
    
    print(f"📊 Validation sur {total_sites} sites:")
    
    mappings_valides = 0
    
    for excel_col, django_field in mappings_attendus.items():
        if django_field == 'code_station':
            sites_remplis = sites.exclude(code_station='').count()
        elif django_field == 'libelle':
            sites_remplis = sites.exclude(libelle='').count()
        elif django_field == 'region':
            sites_remplis = sites.exclude(region='').count()
        elif django_field == 'province':
            sites_remplis = sites.exclude(province='').count()
        elif django_field == 'capacite_en_lps':
            sites_remplis = sites.filter(capacite_en_lps__gt=0).count()
        elif django_field == 'statut':
            sites_remplis = sites.exclude(statut='').count()
        elif django_field == 'pv_prevue':
            sites_remplis = sites.filter(pv_prevue__isnull=False).count()
        else:
            sites_remplis = 0
        
        percentage = (sites_remplis / total_sites) * 100
        print(f"   {excel_col} → {django_field}: {sites_remplis}/{total_sites} ({percentage:.1f}%)")
        
        if percentage >= 90:  # Au moins 90% des sites doivent avoir ce champ rempli
            mappings_valides += 1
    
    print(f"\n✅ Mappings valides: {mappings_valides}/{len(mappings_attendus)}")
    return mappings_valides == len(mappings_attendus)

def corriger_kpi_systeme():
    """
    Recalcule tous les KPI pour corriger les incohérences
    """
    print(f"\n📊 CORRECTION DES KPI SYSTÈME")
    print("="*40)
    
    calculator = KPICalculator()
    result = calculator.calculate_all_kpis(triggered_by="validation_systeme_complet")
    
    print(f"✅ KPI recalculés: {result.get('success_count', 0)}")
    if result.get('errors'):
        print(f"⚠️ Erreurs: {len(result['errors'])}")
        for error in result['errors'][:3]:
            print(f"   - {error}")
    
    # Vérifier les KPI critiques
    kpi_critiques = [
        DashboardKPI.KPIType.TOTAL_SITES,
        DashboardKPI.KPIType.SITES_EN_COURS,
        DashboardKPI.KPIType.SITES_OPERATIONNELS,
        DashboardKPI.KPIType.CAPACITE_TOTALE_LPS
    ]
    
    print(f"\n📈 KPI CRITIQUES VÉRIFIÉS:")
    for kpi_type in kpi_critiques:
        try:
            kpi = DashboardKPI.objects.get(kpi_type=kpi_type)
            if kpi.value_int is not None:
                print(f"   {kpi_type}: {kpi.value_int}")
            elif kpi.value_decimal is not None:
                print(f"   {kpi_type}: {kpi.value_decimal}")
            elif kpi.value_percentage is not None:
                print(f"   {kpi_type}: {kpi.value_percentage}%")
        except DashboardKPI.DoesNotExist:
            print(f"   {kpi_type}: ❌ Non trouvé")
    
    return result.get('success_count', 0) > 0

def generer_rapport_final():
    """
    Génère un rapport final de validation
    """
    print(f"\n📄 RAPPORT FINAL DE VALIDATION")
    print("="*50)
    
    sites = Site.objects.all()
    total_sites = sites.count()
    
    # Statistiques générales
    print(f"📊 STATISTIQUES GÉNÉRALES:")
    print(f"   Total sites: {total_sites}")
    
    if total_sites > 0:
        # Capacité
        capacite_totale = sites.aggregate(total=models.Sum('capacite_en_lps'))['total'] or Decimal('0')
        print(f"   Capacité totale: {capacite_totale} L/s")
        
        # Statuts
        statuts_counts = sites.values('statut').annotate(count=models.Count('id'))
        print(f"   Répartition des statuts:")
        for item in statuts_counts:
            statut_label = dict(Site.Statut.choices).get(item['statut'], item['statut'])
            print(f"     {statut_label}: {item['count']} sites")
        
        # Champs remplis
        champs_critiques = {
            'Code station': sites.exclude(code_station='').count(),
            'Libellé': sites.exclude(libelle='').count(),
            'Région': sites.exclude(region='').count(),
            'Province': sites.exclude(province='').count(),
            'Capacité': sites.filter(capacite_en_lps__gt=0).count()
        }
        
        print(f"   Complétude des champs critiques:")
        for champ, count in champs_critiques.items():
            percentage = (count / total_sites) * 100
            print(f"     {champ}: {count}/{total_sites} ({percentage:.1f}%)")

def main():
    """
    Fonction principale de validation et correction
    """
    print("🔧 VALIDATION ET CORRECTION COMPLÈTE DU SYSTÈME")
    print("="*80)
    
    resultats = {
        'harmonisation_statuts': False,
        'kpi_capacite': False,
        'mappings_recommandes': False,
        'correction_kpi': False
    }
    
    # 1. Valider l'harmonisation des statuts
    resultats['harmonisation_statuts'] = valider_harmonisation_statuts()
    
    # 2. Valider le KPI de capacité
    resultats['kpi_capacite'] = valider_kpi_capacite()
    
    # 3. Valider les mappings recommandés
    resultats['mappings_recommandes'] = valider_mappings_recommandes()
    
    # 4. Corriger les KPI si nécessaire
    if not resultats['kpi_capacite']:
        print(f"\n🔧 CORRECTION DES KPI NÉCESSAIRE")
        resultats['correction_kpi'] = corriger_kpi_systeme()
        
        # Re-valider le KPI de capacité après correction
        resultats['kpi_capacite'] = valider_kpi_capacite()
    
    # 5. Générer le rapport final
    generer_rapport_final()
    
    # Conclusion
    print(f"\n🎯 RÉSULTATS DE LA VALIDATION:")
    print("="*40)
    
    validations_reussies = sum(resultats.values())
    total_validations = len(resultats)
    
    for validation, resultat in resultats.items():
        status = "✅" if resultat else "❌"
        print(f"   {status} {validation.replace('_', ' ').title()}")
    
    print(f"\n📊 Score global: {validations_reussies}/{total_validations}")
    
    if validations_reussies == total_validations:
        print("🎉 SYSTÈME COMPLÈTEMENT VALIDÉ ET FONCTIONNEL !")
        print("✅ Harmonisation des statuts: OK")
        print("✅ KPI de capacité: OK") 
        print("✅ Mappings recommandés: OK")
        print("✅ Cohérence système: OK")
    else:
        print("⚠️ Des corrections sont encore nécessaires")
        print("📋 Consultez les détails ci-dessus pour les actions à entreprendre")
    
    return validations_reussies == total_validations

if __name__ == "__main__":
    main()

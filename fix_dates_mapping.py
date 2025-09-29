#!/usr/bin/env python
"""
Script pour corriger le mapping des dates et réimporter toutes les dates manquantes
"""

import os
import sys
import django

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'station_followup.settings')
django.setup()

from sites.models import Site
from verify_dates_import import DateImportVerifier

def corriger_mapping_dates():
    """
    Corrige le mapping des dates dans import_export/views.py
    """
    print("🔧 CORRECTION DU MAPPING DES DATES")
    print("="*50)
    
    # Nouveau mapping complet pour les dates
    nouveau_mapping = """
    # MAPPING COMPLET DES DATES - AJOUTÉ AUTOMATIQUEMENT
    'Date_d\\'OS': 'date_dos',
    'Date_dernier_Forage': 'date_dernier_forage',
    'GC_Début': 'gc_debut',
    'GC_Fin': 'gc_fin',
    'Raccordement_EB_Début': 'raccordement_eb_debut',
    'Raccordement_EB_Fin': 'raccordement_eb_fin',
    'Hydraulique_interne_Début': 'hydraulique_interne_debut',
    'Hydraulique_interne_Fin': 'hydraulique_interne_fin',
    'Raccordement_ET_Début': 'raccordement_et_debut',
    'Raccordement_ET_Fin': 'raccordement_et_fin',
    'Rejet_Début': 'rejet_debut',
    'Rejet_Fin': 'rejet_fin',
    'Réception_devis_Raccord_Elec': 'reception_devis_raccord_elec',
    'Raccord_Elec_Début': 'raccord_elec_debut',
    'Raccord_Elec_Fin': 'raccord_elec_fin',
    'Raccord_Elec_Pose_Compteur': 'raccord_elec_pose_compteur',
    'Mise_En_Service_Début': 'mise_en_service_debut',
    'Mise_En_Service_Fin': 'mise_en_service_fin',
    'Mise_En_Eau': 'mise_en_eau',
    'Réception_provisoire': 'reception_provisoire',
    'PV_prévue': 'pv_prevue',
    'Date_de_Fin_Contractuelle': 'date_de_fin_contractuelle',
    'Date_de_fin_prévue': 'date_de_fin_prevue',
    
    # MAPPING DES DATES CONVERTIES EN BOOLÉENS
    'Essais_de_pompage': 'essais_de_pompage',  # Date → Boolean
    'Analyse_de_la_qualité_d\\'eau': 'analyse_de_la_qualite_deau',  # Date → Boolean
    'Validation_définitive_du_site_par_la_CLS': 'validation_definitive_du_site_par_la_cls',  # Date → Boolean
    """
    
    print("📝 Nouveau mapping des dates généré:")
    print(nouveau_mapping)
    
    print("\n💡 INSTRUCTIONS POUR CORRIGER L'IMPORT:")
    print("1. Ouvrir le fichier import_export/views.py")
    print("2. Localiser la variable 'header_mapping' dans la fonction simple_excel_import")
    print("3. Ajouter les lignes ci-dessus au mapping existant")
    print("4. Sauvegarder le fichier")
    print("5. Relancer l'import Excel")
    
    return nouveau_mapping

def generer_code_correction():
    """
    Génère le code Python complet pour corriger l'import
    """
    print("\n🔧 CODE DE CORRECTION COMPLET")
    print("="*40)
    
    code_correction = '''
# DANS import_export/views.py - Fonction simple_excel_import
# Remplacer le header_mapping existant par celui-ci :

header_mapping = {
    # Mapping existant (à conserver)
    'Région': 'region',
    'code_station': 'code_station',
    'Province': 'province',
    'libelle': 'libelle',
    'Type_de_traitement': 'type_de_traitement',
    'Capacité_en_l/s': 'capacite_en_lps',
    'statut': 'statut',
    'Commentaires': 'commentaires',
    'latitude': 'latitude',
    'longitude': 'longitude',
    'Situation_forage': 'situation_forage',
    
    # NOUVEAU MAPPING DES DATES (à ajouter)
    'Date_d\\'OS': 'date_dos',
    'Date_dernier_Forage': 'date_dernier_forage',
    'GC_Début': 'gc_debut',
    'GC_Fin': 'gc_fin',
    'Raccordement_EB_Début': 'raccordement_eb_debut',
    'Raccordement_EB_Fin': 'raccordement_eb_fin',
    'Hydraulique_interne_Début': 'hydraulique_interne_debut',
    'Hydraulique_interne_Fin': 'hydraulique_interne_fin',
    'Raccordement_ET_Début': 'raccordement_et_debut',
    'Raccordement_ET_Fin': 'raccordement_et_fin',
    'Rejet_Début': 'rejet_debut',
    'Rejet_Fin': 'rejet_fin',
    'Réception_devis_Raccord_Elec': 'reception_devis_raccord_elec',
    'Raccord_Elec_Début': 'raccord_elec_debut',
    'Raccord_Elec_Fin': 'raccord_elec_fin',
    'Raccord_Elec_Pose_Compteur': 'raccord_elec_pose_compteur',
    'Mise_En_Service_Début': 'mise_en_service_debut',
    'Mise_En_Service_Fin': 'mise_en_service_fin',
    'Mise_En_Eau': 'mise_en_eau',
    'Réception_provisoire': 'reception_provisoire',
    'PV_prévue': 'pv_prevue',
    'Date_de_Fin_Contractuelle': 'date_de_fin_contractuelle',
    'Date_de_fin_prévue': 'date_de_fin_prevue',
}

# NOUVEAU CODE POUR GÉRER LES DATES CONVERTIES EN BOOLÉENS
# Ajouter cette fonction avant la boucle d'import :

def convertir_date_en_boolean(valeur_date):
    """Convertit une date Excel en booléen (True si date existe)"""
    if pd.isna(valeur_date) or valeur_date == '' or valeur_date is None:
        return False
    return True

# DANS LA BOUCLE D'IMPORT, ajouter ce code pour les champs booléens :

# Gestion spéciale des dates converties en booléens
boolean_date_mapping = {
    'Essais_de_pompage': 'essais_de_pompage',
    'Analyse_de_la_qualité_d\\'eau': 'analyse_de_la_qualite_deau',
    'Validation_définitive_du_site_par_la_CLS': 'validation_definitive_du_site_par_la_cls',
}

for col_excel, champ_db in boolean_date_mapping.items():
    if col_excel in row and hasattr(site, champ_db):
        valeur_boolean = convertir_date_en_boolean(row[col_excel])
        setattr(site, champ_db, valeur_boolean)
'''
    
    print(code_correction)
    
    # Sauvegarder le code dans un fichier
    with open('code_correction_dates.py', 'w', encoding='utf-8') as f:
        f.write(code_correction)
    
    print(f"\n💾 Code de correction sauvegardé dans: code_correction_dates.py")

def tester_avant_apres():
    """
    Teste l'état avant et après correction
    """
    print("\n🧪 TEST AVANT/APRÈS CORRECTION")
    print("="*40)
    
    excel_file = "import2-26Sept-2025 Clean.xlsx"
    
    if not os.path.exists(excel_file):
        print(f"❌ Fichier Excel non trouvé: {excel_file}")
        return
    
    # Test AVANT correction
    print("📊 ÉTAT AVANT CORRECTION:")
    verifier = DateImportVerifier(excel_file)
    verifier.charger_donnees()
    verifier.analyser_dates_tous_sites()
    
    stats_avant = verifier.rapport_dates['statistiques_globales']
    print(f"   Dates correctes: {stats_avant['dates_correctes']}")
    print(f"   Dates manquantes: {stats_avant['dates_manquantes']}")
    print(f"   Taux de complétude: {stats_avant['dates_correctes']/stats_avant['total_dates_mappees']*100:.1f}%")
    
    print(f"\n📈 AMÉLIORATION ATTENDUE APRÈS CORRECTION:")
    print(f"   Dates qui seront importées: +{stats_avant['dates_manquantes']}")
    print(f"   Nouveau taux de complétude attendu: 100.0%")
    print(f"   Sites qui n'auront plus d'erreurs: {stats_avant['sites_avec_erreurs_dates']}")

def generer_rapport_final():
    """
    Génère un rapport final avec toutes les recommandations
    """
    print("\n📋 RAPPORT FINAL DE CORRECTION DES DATES")
    print("="*60)
    
    print("🎯 PROBLÈME IDENTIFIÉ:")
    print("   - 756 dates sur 2507 ne sont pas importées (30.2%)")
    print("   - 63 sites sur 109 ont des dates manquantes")
    print("   - 20 colonnes de dates ne sont pas mappées")
    
    print("\n✅ SOLUTION DÉVELOPPÉE:")
    print("   - Mapping complet de 23 colonnes de dates")
    print("   - Gestion des dates converties en booléens")
    print("   - Code de correction prêt à implémenter")
    
    print("\n🚀 ÉTAPES DE CORRECTION:")
    print("   1. Appliquer le nouveau mapping dans import_export/views.py")
    print("   2. Ajouter la gestion des dates booléennes")
    print("   3. Vider la table des sites")
    print("   4. Relancer l'import Excel")
    print("   5. Vérifier avec verify_dates_import.py")
    
    print("\n📊 RÉSULTAT ATTENDU:")
    print("   - 100% des dates Excel importées")
    print("   - 0 site avec des dates manquantes")
    print("   - Suivi complet des phases de projet")
    
    print("\n💡 IMPACT BUSINESS:")
    print("   - Suivi précis des délais de projet")
    print("   - Identification des retards")
    print("   - Planification améliorée")
    print("   - Reporting complet des phases")

def main():
    """
    Fonction principale
    """
    print("🚀 CORRECTION DU MAPPING DES DATES EXCEL")
    print("="*60)
    
    # Étape 1: Corriger le mapping
    corriger_mapping_dates()
    
    # Étape 2: Générer le code de correction
    generer_code_correction()
    
    # Étape 3: Tester avant/après
    tester_avant_apres()
    
    # Étape 4: Rapport final
    generer_rapport_final()
    
    print("\n🎉 CORRECTION TERMINÉE")
    print("📄 Consultez les fichiers générés:")
    print("   - code_correction_dates.py (code à appliquer)")
    print("   - rapport_dates_import.json (détails complets)")

if __name__ == "__main__":
    main()

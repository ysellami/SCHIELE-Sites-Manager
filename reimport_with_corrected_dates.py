#!/usr/bin/env python
"""
Script pour réimporter les données Excel avec le mapping des dates corrigé
"""

import os
import sys
import django

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'station_followup.settings')
django.setup()

from sites.models import Site
from verify_dates_import import DateImportVerifier

def reimporter_donnees():
    """
    Réimporte les données avec le nouveau mapping
    """
    print("🚀 RÉIMPORT AVEC MAPPING DATES CORRIGÉ")
    print("="*50)
    
    excel_file = "import2-26Sept-2025 Clean.xlsx"
    
    if not os.path.exists(excel_file):
        print(f"❌ Fichier Excel non trouvé: {excel_file}")
        return False
    
    # Vérifier l'état initial
    sites_avant = Site.objects.count()
    print(f"📊 Sites avant import: {sites_avant}")
    
    print(f"\n💡 INSTRUCTIONS POUR RÉIMPORTER:")
    print(f"1. Ouvrir l'interface web Django : http://127.0.0.1:8000/import-export/")
    print(f"2. Cliquer sur 'Import Sites'")
    print(f"3. Sélectionner le fichier: {excel_file}")
    print(f"4. Lancer l'import")
    print(f"5. Revenir ici pour vérifier les résultats")
    
    input("\n⏸️ Appuyez sur Entrée après avoir effectué l'import via l'interface web...")
    
    # Vérifier l'état après import
    sites_apres = Site.objects.count()
    print(f"\n📊 Sites après import: {sites_apres}")
    print(f"   Sites importés: +{sites_apres - sites_avant}")
    
    if sites_apres == 0:
        print("❌ Aucun site importé - vérifiez l'import via l'interface web")
        return False
    
    print("✅ Import réussi !")
    return True

def verifier_dates_apres_import():
    """
    Vérifie les dates après l'import
    """
    print(f"\n🔍 VÉRIFICATION DES DATES APRÈS IMPORT")
    print("="*50)
    
    excel_file = "import2-26Sept-2025 Clean.xlsx"
    
    # Utiliser notre vérificateur de dates
    verifier = DateImportVerifier(excel_file)
    success = verifier.executer_verification()
    
    if success:
        stats = verifier.rapport_dates['statistiques_globales']
        
        if stats['total_dates_mappees'] > 0:
            print(f"\n📊 RÉSULTATS DE LA VÉRIFICATION:")
            print(f"   Total sites: {stats['total_sites']}")
            print(f"   Sites avec erreurs de dates: {stats['sites_avec_erreurs_dates']}")
            print(f"   Dates correctes: {stats['dates_correctes']}")
            print(f"   Dates manquantes: {stats['dates_manquantes']}")
            print(f"   Taux de complétude: {stats['dates_correctes']/stats['total_dates_mappees']*100:.1f}%")
            
            # Comparer avec l'état précédent
            print(f"\n📈 AMÉLIORATION:")
            print(f"   Avant correction: 69.8% de complétude")
            print(f"   Après correction: {stats['dates_correctes']/stats['total_dates_mappees']*100:.1f}% de complétude")
            
            amelioration = (stats['dates_correctes']/stats['total_dates_mappees']*100) - 69.8
            print(f"   Amélioration: +{amelioration:.1f} points de pourcentage")
            
            if stats['dates_manquantes'] == 0:
                print("🎉 SUCCÈS TOTAL: Toutes les dates sont maintenant importées !")
                return True
            else:
                print(f"⚠️ Il reste {stats['dates_manquantes']} dates manquantes à corriger")
                return False
        else:
            print("⚠️ Aucune donnée à analyser - import probablement échoué")
            return False
    
    return False

def analyser_echantillon_sites():
    """
    Analyse un échantillon de sites pour vérifier les nouvelles dates
    """
    print(f"\n🔍 ANALYSE D'ÉCHANTILLON DE SITES")
    print("="*40)
    
    # Prendre les 3 premiers sites
    sites = Site.objects.all()[:3]
    
    if not sites:
        print("❌ Aucun site trouvé")
        return
    
    for site in sites:
        print(f"\n🏗️ {site.code_station} - {site.libelle}")
        
        # Vérifier les nouvelles dates importées
        nouvelles_dates = [
            ('Date d\'OS', site.date_dos),
            ('Date dernier forage', site.date_dernier_forage),
            ('GC Début', site.gc_debut),
            ('GC Fin', site.gc_fin),
            ('Raccordement EB Début', site.raccordement_eb_debut),
            ('Raccordement EB Fin', site.raccordement_eb_fin),
            ('Hydraulique interne Début', site.hydraulique_interne_debut),
            ('Hydraulique interne Fin', site.hydraulique_interne_fin),
            ('Raccordement ET Début', site.raccordement_et_debut),
            ('Raccordement ET Fin', site.raccordement_et_fin),
            ('Rejet Début', site.rejet_debut),
            ('Rejet Fin', site.rejet_fin),
            ('Raccord Elec Début', site.raccord_elec_debut),
            ('Raccord Elec Fin', site.raccord_elec_fin),
            ('Mise En Service Début', site.mise_en_service_debut),
            ('Mise En Service Fin', site.mise_en_service_fin),
            ('Mise En Eau', site.mise_en_eau),
        ]
        
        dates_remplies = 0
        for nom_date, valeur_date in nouvelles_dates:
            if valeur_date:
                print(f"   ✅ {nom_date}: {valeur_date}")
                dates_remplies += 1
            else:
                print(f"   ⚪ {nom_date}: Non renseigné")
        
        print(f"   📊 Dates renseignées: {dates_remplies}/{len(nouvelles_dates)} ({dates_remplies/len(nouvelles_dates)*100:.1f}%)")
        
        # Vérifier les booléens
        print(f"   🔘 Essais de pompage: {site.essais_de_pompage}")
        print(f"   🔘 Analyse qualité eau: {site.analyse_de_la_qualite_deau}")
        print(f"   🔘 Validation CLS: {site.validation_definitive_du_site_par_la_cls}")

def generer_rapport_final():
    """
    Génère un rapport final des résultats
    """
    print(f"\n📋 RAPPORT FINAL")
    print("="*30)
    
    sites_total = Site.objects.count()
    
    if sites_total == 0:
        print("❌ Aucun site importé")
        print("💡 Vérifiez que l'import a été effectué via l'interface web")
        return
    
    print(f"✅ {sites_total} sites importés avec succès")
    
    # Compter les sites avec des dates
    sites_avec_dates = 0
    total_dates_remplies = 0
    total_dates_possibles = 0
    
    for site in Site.objects.all():
        dates_site = [
            site.date_dos, site.date_dernier_forage, site.gc_debut, site.gc_fin,
            site.raccordement_eb_debut, site.raccordement_eb_fin,
            site.hydraulique_interne_debut, site.hydraulique_interne_fin,
            site.raccordement_et_debut, site.raccordement_et_fin,
            site.rejet_debut, site.rejet_fin,
            site.raccord_elec_debut, site.raccord_elec_fin,
            site.mise_en_service_debut, site.mise_en_service_fin,
            site.mise_en_eau, site.reception_provisoire
        ]
        
        dates_remplies = sum(1 for date in dates_site if date)
        total_dates_remplies += dates_remplies
        total_dates_possibles += len(dates_site)
        
        if dates_remplies > 0:
            sites_avec_dates += 1
    
    print(f"📊 Sites avec au moins une date: {sites_avec_dates}/{sites_total} ({sites_avec_dates/sites_total*100:.1f}%)")
    print(f"📊 Total dates remplies: {total_dates_remplies}/{total_dates_possibles} ({total_dates_remplies/total_dates_possibles*100:.1f}%)")
    
    print(f"\n🎯 CONCLUSION:")
    if total_dates_remplies > 0:
        print("✅ Le nouveau mapping des dates fonctionne !")
        print("✅ Les dates sont maintenant importées correctement")
    else:
        print("❌ Le mapping des dates ne semble pas fonctionner")
        print("💡 Vérifiez les corrections dans import_export/views.py")

def main():
    """
    Fonction principale
    """
    print("🧪 RÉIMPORT ET VÉRIFICATION DES DATES CORRIGÉES")
    print("="*60)
    
    # Étape 1: Réimporter les données
    success_import = reimporter_donnees()
    
    if not success_import:
        print("\n❌ Import non effectué - suivez les instructions")
        return
    
    # Étape 2: Vérifier les dates après import
    success_verification = verifier_dates_apres_import()
    
    # Étape 3: Analyser un échantillon
    analyser_echantillon_sites()
    
    # Étape 4: Rapport final
    generer_rapport_final()
    
    # Conclusion
    print(f"\n🎯 CONCLUSION FINALE:")
    if success_verification:
        print("🎉 SUCCÈS TOTAL: Le mapping des dates a été corrigé avec succès !")
        print("✅ Toutes les dates Excel sont maintenant importées")
    else:
        print("⚠️ Des améliorations sont encore possibles")
        print("📄 Consultez le rapport détaillé: rapport_dates_import.json")

if __name__ == "__main__":
    main()

#!/usr/bin/env python
"""
Script pour corriger les problèmes dans le fichier Excel avant import
"""

import pandas as pd
import numpy as np
from datetime import datetime

def corriger_dates_invalides():
    """
    Corrige les dates invalides dans le fichier Excel
    """
    print("🔧 CORRECTION DES DATES INVALIDES DANS EXCEL")
    print("="*60)
    
    excel_file = "import2-26Sept-2025 Clean.xlsx"
    excel_file_corrige = "import2-26Sept-2025 Clean_CORRIGE.xlsx"
    
    # Charger le fichier Excel
    df = pd.read_excel(excel_file)
    print(f"📊 Fichier chargé: {len(df)} lignes")
    
    # Colonnes de dates à corriger
    colonnes_dates = [
        'Date_d\'OS', 'Date_dernier_Forage', 'GC_Début', 'GC_Fin',
        'Mise_En_Service_Début', 'Mise_En_Service_Fin', 'Mise_En_Eau',
        'Raccordement_EB_Début', 'Raccordement_EB_Fin',
        'Hydraulique_interne_Début', 'Hydraulique_interne_Fin',
        'Raccordement_ET_Début', 'Raccordement_ET_Fin',
        'Rejet_Début', 'Rejet_Fin',
        'Réception_devis_Raccord_Elec', 'Raccord_Elec_Début', 'Raccord_Elec_Fin',
        'Raccord_Elec_Pose_Compteur', 'Date_de_Fin_Contractuelle', 'Date_de_fin_prévue'
    ]
    
    corrections_effectuees = 0
    
    for col in colonnes_dates:
        if col in df.columns:
            print(f"\n🔍 Correction colonne: {col}")
            
            for index, valeur in df[col].items():
                if pd.notna(valeur) and isinstance(valeur, str):
                    valeur_str = str(valeur).strip().lower()
                    
                    # Détecter les valeurs non-dates
                    valeurs_invalides = [
                        'bloqué', 'bloque', 'mis en eau', 'en cours', 'non défini',
                        'non defini', 'à définir', 'a definir', 'n/a', 'na'
                    ]
                    
                    if any(invalid in valeur_str for invalid in valeurs_invalides):
                        print(f"   Ligne {index+2}: '{valeur}' → NaN")
                        df.at[index, col] = np.nan
                        corrections_effectuees += 1
                    
                    # Corriger les dates impossibles comme 30/02/2025
                    elif '30/02/' in valeur_str or '31/02/' in valeur_str:
                        print(f"   Ligne {index+2}: Date impossible '{valeur}' → NaN")
                        df.at[index, col] = np.nan
                        corrections_effectuees += 1
    
    print(f"\n✅ Corrections effectuées: {corrections_effectuees}")
    
    # Sauvegarder le fichier corrigé
    df.to_excel(excel_file_corrige, index=False)
    print(f"💾 Fichier corrigé sauvegardé: {excel_file_corrige}")
    
    return excel_file_corrige, corrections_effectuees > 0

def valider_fichier_corrige(fichier_corrige):
    """
    Valide que le fichier corrigé n'a plus de problèmes
    """
    print(f"\n✅ VALIDATION DU FICHIER CORRIGÉ")
    print("="*50)
    
    df = pd.read_excel(fichier_corrige)
    
    # Vérifier les champs requis
    champs_requis = ['Région', 'Province', 'code_station', 'libelle']
    lignes_problematiques = 0
    
    for index, row in df.iterrows():
        problemes = []
        
        for champ in champs_requis:
            if pd.isna(row.get(champ)) or str(row.get(champ)).strip() == '':
                problemes.append(f"Champ requis manquant: {champ}")
        
        if problemes:
            lignes_problematiques += 1
    
    print(f"📊 Lignes avec champs requis manquants: {lignes_problematiques}")
    
    # Vérifier les capacités
    capacites_invalides = 0
    for index, row in df.iterrows():
        capacite = row.get('Capacité_en_l/s')
        if pd.isna(capacite):
            capacites_invalides += 1
    
    print(f"📊 Lignes avec capacité manquante: {capacites_invalides}")
    
    # Vérifier les statuts
    statuts_invalides = 0
    for index, row in df.iterrows():
        statut = row.get('statut')
        if pd.isna(statut) or str(statut).strip() == '':
            statuts_invalides += 1
    
    print(f"📊 Lignes avec statut manquant: {statuts_invalides}")
    
    total_problemes = lignes_problematiques + capacites_invalides + statuts_invalides
    
    if total_problemes == 0:
        print("🎉 FICHIER CORRIGÉ VALIDÉ - PRÊT POUR L'IMPORT")
        return True
    else:
        print(f"⚠️ {total_problemes} problèmes restants détectés")
        return False

def main():
    """
    Fonction principale de correction
    """
    print("🔧 CORRECTION DU FICHIER EXCEL POUR IMPORT")
    print("="*80)
    
    # 1. Corriger les dates invalides
    fichier_corrige, corrections_faites = corriger_dates_invalides()
    
    if not corrections_faites:
        print("✅ Aucune correction nécessaire")
        fichier_corrige = "import2-26Sept-2025 Clean.xlsx"
    
    # 2. Valider le fichier corrigé
    fichier_valide = valider_fichier_corrige(fichier_corrige)
    
    # 3. Conclusion
    print(f"\n🎯 RÉSULTATS:")
    print("="*30)
    
    if fichier_valide:
        print("✅ Fichier Excel corrigé et validé")
        print(f"📁 Fichier à utiliser: {fichier_corrige}")
        print("\n📋 PROCHAINES ÉTAPES:")
        print("1. Utiliser le fichier corrigé pour l'import")
        print("2. Aller sur http://127.0.0.1:8000/import-export/")
        print("3. Importer le fichier corrigé")
        print("4. Vérifier que l'import se fait sans erreur")
    else:
        print("❌ Le fichier contient encore des problèmes")
        print("📋 Vérifiez les détails ci-dessus")
    
    return fichier_valide

if __name__ == "__main__":
    main()

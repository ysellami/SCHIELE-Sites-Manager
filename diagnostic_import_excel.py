#!/usr/bin/env python
"""
Script de diagnostic approfondi pour l'import Excel
Identifie les problèmes spécifiques qui causent les erreurs
"""

import os
import sys
import django

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'station_followup.settings')
django.setup()

from sites.models import Site
import pandas as pd
from decimal import Decimal, InvalidOperation
from datetime import datetime

def analyser_fichier_excel_detaille():
    """
    Analyse détaillée du fichier Excel pour identifier les problèmes
    """
    print("🔍 DIAGNOSTIC APPROFONDI DU FICHIER EXCEL")
    print("="*70)
    
    excel_file = "import2-26Sept-2025 Clean_CORRIGE.xlsx"
    
    if not os.path.exists(excel_file):
        print(f"❌ Fichier Excel non trouvé: {excel_file}")
        return False
    
    # Charger le fichier Excel
    df = pd.read_excel(excel_file)
    print(f"📊 Fichier chargé: {len(df)} lignes, {len(df.columns)} colonnes")
    
    # Analyser chaque ligne pour détecter les problèmes
    problemes = []
    
    for index, row in df.iterrows():
        ligne_num = index + 1
        problemes_ligne = []
        
        # Vérifier les champs requis
        champs_requis = {
            'Région': row.get('Région'),
            'Province': row.get('Province'),
            'code_station': row.get('code_station'),
            'libelle': row.get('libelle')
        }
        
        for champ, valeur in champs_requis.items():
            if pd.isna(valeur) or str(valeur).strip() == '':
                problemes_ligne.append(f"Champ requis manquant: {champ}")
        
        # Vérifier la capacité
        capacite = row.get('Capacité_en_l/s')
        if pd.isna(capacite):
            problemes_ligne.append("Capacité manquante")
        else:
            try:
                Decimal(str(capacite))
            except (InvalidOperation, ValueError):
                problemes_ligne.append(f"Capacité invalide: {capacite}")
        
        # Vérifier le statut
        statut = row.get('statut')
        if pd.isna(statut) or str(statut).strip() == '':
            problemes_ligne.append("Statut manquant")
        
        # Vérifier les dates problématiques
        colonnes_dates = [
            'Date_d\'OS', 'Date_dernier_Forage', 'GC_Début', 'GC_Fin',
            'Mise_En_Service_Début', 'Mise_En_Service_Fin', 'Mise_En_Eau'
        ]
        
        for col_date in colonnes_dates:
            if col_date in df.columns:
                valeur_date = row.get(col_date)
                if pd.notna(valeur_date):
                    # Tester la conversion de date
                    try:
                        if isinstance(valeur_date, str):
                            # Essayer plusieurs formats
                            formats = ['%d/%m/%Y', '%Y-%m-%d', '%d-%m-%Y']
                            date_valide = False
                            for fmt in formats:
                                try:
                                    datetime.strptime(valeur_date, fmt)
                                    date_valide = True
                                    break
                                except ValueError:
                                    continue
                            if not date_valide:
                                problemes_ligne.append(f"Date invalide {col_date}: {valeur_date}")
                    except Exception as e:
                        problemes_ligne.append(f"Erreur date {col_date}: {e}")
        
        if problemes_ligne:
            problemes.append({
                'ligne': ligne_num,
                'code_station': row.get('code_station', 'N/A'),
                'problemes': problemes_ligne
            })
    
    # Afficher les résultats
    print(f"\n📊 RÉSULTATS DU DIAGNOSTIC:")
    print(f"   Total lignes analysées: {len(df)}")
    print(f"   Lignes avec problèmes: {len(problemes)}")
    print(f"   Lignes valides: {len(df) - len(problemes)}")
    
    if problemes:
        print(f"\n❌ PROBLÈMES DÉTECTÉS:")
        for i, prob in enumerate(problemes[:10]):  # Afficher les 10 premiers
            print(f"\n   Ligne {prob['ligne']} - Station: {prob['code_station']}")
            for p in prob['problemes']:
                print(f"     • {p}")
        
        if len(problemes) > 10:
            print(f"\n   ... et {len(problemes) - 10} autres lignes avec problèmes")
    else:
        print(f"\n✅ Aucun problème détecté dans le fichier Excel")
    
    return len(problemes) == 0

def tester_mapping_colonnes():
    """
    Teste le mapping des colonnes Excel vers Django
    """
    print(f"\n🔧 TEST DU MAPPING DES COLONNES")
    print("="*50)
    
    excel_file = "import2-26Sept-2025 Clean_CORRIGE.xlsx"
    df = pd.read_excel(excel_file)
    
    # Mapping attendu (copié du script d'import)
    header_mapping = {
        'région': 'region',
        'region': 'region',
        'code station': 'code_station',
        'code_station': 'code_station',
        'code': 'code_station',
        'province': 'province',
        'libellé': 'libelle',
        'libelle': 'libelle',
        'nom': 'libelle',
        'capacité (l/s)': 'capacite_en_lps',
        'capacité_en_l/s': 'capacite_en_lps',
        'capacite_en_lps': 'capacite_en_lps',
        'capacité': 'capacite_en_lps',
        'capacite': 'capacite_en_lps',
        'type de traitement': 'type_de_traitement',
        'type_de_traitement': 'type_de_traitement',
        'statut': 'statut'
    }
    
    print(f"📋 Colonnes dans Excel:")
    colonnes_mappees = 0
    colonnes_non_mappees = []
    
    for col in df.columns:
        col_lower = col.lower()
        if col_lower in header_mapping:
            django_field = header_mapping[col_lower]
            print(f"   ✅ '{col}' → '{django_field}'")
            colonnes_mappees += 1
        else:
            print(f"   ⚠️ '{col}' → Non mappé")
            colonnes_non_mappees.append(col)
    
    print(f"\n📊 Résumé mapping:")
    print(f"   Colonnes mappées: {colonnes_mappees}")
    print(f"   Colonnes non mappées: {len(colonnes_non_mappees)}")
    
    if colonnes_non_mappees:
        print(f"\n❌ Colonnes non mappées:")
        for col in colonnes_non_mappees:
            print(f"     • {col}")
    
    return len(colonnes_non_mappees) == 0

def simuler_import_ligne():
    """
    Simule l'import d'une ligne pour identifier les erreurs
    """
    print(f"\n🧪 SIMULATION D'IMPORT D'UNE LIGNE")
    print("="*50)
    
    excel_file = "import2-26Sept-2025 Clean_CORRIGE.xlsx"
    df = pd.read_excel(excel_file)
    
    # Prendre la première ligne
    if len(df) == 0:
        print("❌ Aucune ligne dans le fichier")
        return False
    
    row = df.iloc[0]
    print(f"📊 Test avec la ligne 1:")
    print(f"   Code station: {row.get('code_station', 'N/A')}")
    print(f"   Libellé: {row.get('libelle', 'N/A')}")
    
    # Simuler la création des données site
    try:
        site_data = {
            'region': str(row.get('Région', '')).strip(),
            'code_station': str(row.get('code_station', '')).strip(),
            'province': str(row.get('Province', '')).strip(),
            'libelle': str(row.get('libelle', '')).strip(),
        }
        
        # Capacité
        capacite_raw = row.get('Capacité_en_l/s', 0)
        if isinstance(capacite_raw, (int, float)):
            site_data['capacite_en_lps'] = Decimal(str(capacite_raw))
        else:
            site_data['capacite_en_lps'] = Decimal(str(capacite_raw).replace(',', '.'))
        
        # Statut
        statut_raw = str(row.get('statut', '')).strip()
        statut_mapping = {
            'MEE': 'mise_en_eau',
            'Livré': 'livre',
            'Non Défini': 'en_preparation',
            'MES': 'mise_en_service',
            'RP en Cours': 'en_execution',
            'RP': 'receptionne',
        }
        site_data['statut'] = statut_mapping.get(statut_raw, 'en_preparation')
        
        # Vérifier les champs requis
        if not all([site_data['region'], site_data['code_station'],
                   site_data['province'], site_data['libelle']]):
            print("❌ Champs requis manquants")
            print(f"   Région: '{site_data['region']}'")
            print(f"   Code station: '{site_data['code_station']}'")
            print(f"   Province: '{site_data['province']}'")
            print(f"   Libellé: '{site_data['libelle']}'")
            return False
        
        print(f"✅ Simulation réussie:")
        print(f"   Région: {site_data['region']}")
        print(f"   Code: {site_data['code_station']}")
        print(f"   Province: {site_data['province']}")
        print(f"   Libellé: {site_data['libelle']}")
        print(f"   Capacité: {site_data['capacite_en_lps']} L/s")
        print(f"   Statut: {site_data['statut']}")
        
        return True
        
    except Exception as e:
        print(f"❌ Erreur lors de la simulation: {e}")
        return False

def main():
    """
    Fonction principale de diagnostic
    """
    print("🔍 DIAGNOSTIC COMPLET DE L'IMPORT EXCEL")
    print("="*80)
    
    resultats = {
        'fichier_valide': False,
        'mapping_ok': False,
        'simulation_ok': False
    }
    
    # 1. Analyser le fichier Excel
    resultats['fichier_valide'] = analyser_fichier_excel_detaille()
    
    # 2. Tester le mapping des colonnes
    resultats['mapping_ok'] = tester_mapping_colonnes()
    
    # 3. Simuler l'import d'une ligne
    resultats['simulation_ok'] = simuler_import_ligne()
    
    # Conclusion
    print(f"\n🎯 RÉSULTATS DU DIAGNOSTIC:")
    print("="*40)
    
    diagnostics_reussis = sum(resultats.values())
    total_diagnostics = len(resultats)
    
    for diagnostic, resultat in resultats.items():
        status = "✅" if resultat else "❌"
        print(f"   {status} {diagnostic.replace('_', ' ').title()}")
    
    print(f"\n📊 Score: {diagnostics_reussis}/{total_diagnostics}")
    
    if diagnostics_reussis == total_diagnostics:
        print("🎉 DIAGNOSTIC COMPLET RÉUSSI !")
        print("✅ Le fichier Excel devrait s'importer sans erreur")
        print("📋 Procédez à l'import via l'interface web")
    else:
        print("⚠️ PROBLÈMES DÉTECTÉS")
        print("📋 Corrigez les problèmes avant de procéder à l'import")
    
    return diagnostics_reussis == total_diagnostics

if __name__ == "__main__":
    main()

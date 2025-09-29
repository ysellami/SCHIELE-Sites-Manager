#!/usr/bin/env python
"""
Script d'analyse de la structure du fichier Excel et du mapping des colonnes
"""

import os
import sys
import django
import pandas as pd

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'station_followup.settings')
django.setup()

from sites.models import Site
from django.db import models

def analyser_structure_excel(fichier_excel):
    """
    Analyse la structure du fichier Excel
    """
    print(f"📊 ANALYSE DE LA STRUCTURE EXCEL: {fichier_excel}")
    print("="*60)
    
    try:
        # Charger le fichier Excel
        df = pd.read_excel(fichier_excel, engine='openpyxl')
        
        print(f"📋 INFORMATIONS GÉNÉRALES:")
        print(f"   Lignes: {len(df)}")
        print(f"   Colonnes: {len(df.columns)}")
        print(f"   Taille mémoire: {df.memory_usage(deep=True).sum() / 1024:.1f} KB")
        
        print(f"\n📝 COLONNES EXCEL ({len(df.columns)}):")
        for i, col in enumerate(df.columns, 1):
            # Analyser le contenu de la colonne
            non_null_count = df[col].notna().sum()
            null_count = df[col].isna().sum()
            unique_count = df[col].nunique()
            
            # Échantillon de valeurs
            sample_values = df[col].dropna().head(3).tolist()
            sample_str = ', '.join([str(v)[:30] + ('...' if len(str(v)) > 30 else '') for v in sample_values])
            
            print(f"   {i:2d}. {col}")
            print(f"       Non-null: {non_null_count}/{len(df)} ({non_null_count/len(df)*100:.1f}%)")
            print(f"       Valeurs uniques: {unique_count}")
            print(f"       Échantillon: {sample_str}")
        
        return df
        
    except Exception as e:
        print(f"❌ Erreur lors de l'analyse: {e}")
        return None

def analyser_modele_site():
    """
    Analyse le modèle Site Django
    """
    print(f"\n🏗️ ANALYSE DU MODÈLE SITE DJANGO")
    print("="*40)
    
    # Obtenir tous les champs du modèle
    champs = Site._meta.get_fields()
    
    print(f"📋 CHAMPS DU MODÈLE ({len(champs)}):")
    
    champs_par_type = {}
    
    for champ in champs:
        type_champ = type(champ).__name__
        
        if type_champ not in champs_par_type:
            champs_par_type[type_champ] = []
        
        champs_par_type[type_champ].append({
            'nom': champ.name,
            'type': type_champ,
            'null': getattr(champ, 'null', False),
            'blank': getattr(champ, 'blank', False),
            'max_length': getattr(champ, 'max_length', None),
        })
    
    for type_champ, champs_liste in champs_par_type.items():
        print(f"\n   📂 {type_champ} ({len(champs_liste)}):")
        for champ in champs_liste:
            details = []
            if champ['null']:
                details.append('null=True')
            if champ['blank']:
                details.append('blank=True')
            if champ['max_length']:
                details.append(f'max_length={champ["max_length"]}')
            
            details_str = f" ({', '.join(details)})" if details else ""
            print(f"      - {champ['nom']}{details_str}")
    
    return champs

def comparer_excel_modele(df, champs_modele):
    """
    Compare les colonnes Excel avec les champs du modèle
    """
    print(f"\n🔍 COMPARAISON EXCEL ↔ MODÈLE DJANGO")
    print("="*50)
    
    # Mapping actuel utilisé dans le code
    mapping_actuel = {
        'Région': 'region',
        'Code Station': 'code_station',
        'Province': 'province',
        'Libellé': 'libelle',
        'Type_de_traitement': 'type_de_traitement',
        'Capacité_en_l/s': 'capacite_en_lps',
        'Date_d\'OS': 'date_dos',
        'Date_de_Fin_Contractuelle': 'date_de_fin_contractuelle',
        'Chef_de_Projet': 'chef_de_projet',
        'Responsable_Travaux': 'responsable_travaux',
        'Commentaires': 'commentaires',
        'GC_Début': 'gc_debut',
        'GC_Fin': 'gc_fin',
        'Latitude': 'latitude',
        'Longitude': 'longitude',
        'Budget_prévisionnel': 'budget_previsionnel',
        'Montant_facturé': 'montant_facture',
        'Montant_payé': 'montant_paye',
        'Statut': 'statut',
        'Avancement': 'avancement',
    }
    
    # Noms des champs du modèle
    noms_champs_modele = {champ.name for champ in champs_modele}
    
    print("📊 MAPPING ACTUEL:")
    colonnes_mappees = set()
    champs_mappes = set()
    
    for col_excel, champ_modele in mapping_actuel.items():
        if col_excel in df.columns:
            status = "✅" if champ_modele in noms_champs_modele else "❌"
            print(f"   {status} '{col_excel}' → {champ_modele}")
            colonnes_mappees.add(col_excel)
            if champ_modele in noms_champs_modele:
                champs_mappes.add(champ_modele)
        else:
            print(f"   ⚠️ '{col_excel}' → {champ_modele} (colonne Excel manquante)")
    
    print(f"\n📋 COLONNES EXCEL NON MAPPÉES ({len(df.columns) - len(colonnes_mappees)}):")
    colonnes_non_mappees = set(df.columns) - colonnes_mappees
    for col in sorted(colonnes_non_mappees):
        # Suggérer un mapping possible
        col_clean = col.lower().replace(' ', '_').replace('\'', '').replace('é', 'e').replace('è', 'e')
        suggestions = [champ for champ in noms_champs_modele if champ.lower() in col_clean or col_clean in champ.lower()]
        suggestion_str = f" → Suggestion: {suggestions[0]}" if suggestions else ""
        print(f"   📝 '{col}'{suggestion_str}")
    
    print(f"\n🏗️ CHAMPS MODÈLE NON MAPPÉS ({len(noms_champs_modele) - len(champs_mappes)}):")
    champs_non_mappes = noms_champs_modele - champs_mappes
    for champ in sorted(champs_non_mappes):
        # Exclure les champs système
        if champ not in ['id', 'created_at', 'updated_at', 'created_by', 'updated_by']:
            print(f"   🔧 {champ}")
    
    return mapping_actuel, colonnes_non_mappees, champs_non_mappes

def generer_mapping_ameliore(df, champs_modele, colonnes_non_mappees, champs_non_mappes):
    """
    Génère un mapping amélioré basé sur l'analyse
    """
    print(f"\n💡 SUGGESTIONS D'AMÉLIORATION DU MAPPING")
    print("="*50)
    
    noms_champs_modele = {champ.name for champ in champs_modele}
    
    suggestions = []
    
    for col_excel in colonnes_non_mappees:
        col_clean = col_excel.lower().replace(' ', '_').replace('\'', '').replace('é', 'e').replace('è', 'e').replace('ç', 'c')
        
        # Recherche de correspondances
        correspondances = []
        for champ_modele in champs_non_mappes:
            if champ_modele in ['id', 'created_at', 'updated_at', 'created_by', 'updated_by']:
                continue
                
            champ_clean = champ_modele.lower()
            
            # Correspondance exacte
            if col_clean == champ_clean:
                correspondances.append((champ_modele, 100))
            # Correspondance partielle
            elif col_clean in champ_clean or champ_clean in col_clean:
                correspondances.append((champ_modele, 80))
            # Correspondance par mots-clés
            elif any(mot in champ_clean for mot in col_clean.split('_') if len(mot) > 2):
                correspondances.append((champ_modele, 60))
        
        if correspondances:
            # Trier par score de correspondance
            correspondances.sort(key=lambda x: x[1], reverse=True)
            meilleure_correspondance = correspondances[0]
            
            suggestions.append({
                'colonne_excel': col_excel,
                'champ_modele': meilleure_correspondance[0],
                'score': meilleure_correspondance[1]
            })
    
    if suggestions:
        print("🎯 NOUVEAUX MAPPINGS SUGGÉRÉS:")
        for suggestion in suggestions:
            score_emoji = "🎯" if suggestion['score'] >= 80 else "💡" if suggestion['score'] >= 60 else "❓"
            print(f"   {score_emoji} '{suggestion['colonne_excel']}' → {suggestion['champ_modele']} (score: {suggestion['score']}%)")
        
        print(f"\n📝 CODE PYTHON POUR LE MAPPING AMÉLIORÉ:")
        print("```python")
        print("# Mapping amélioré à ajouter dans import_export/views.py")
        print("header_mapping.update({")
        for suggestion in suggestions:
            if suggestion['score'] >= 60:  # Seulement les suggestions fiables
                print(f"    '{suggestion['colonne_excel']}': '{suggestion['champ_modele']}',")
        print("})")
        print("```")
    else:
        print("✅ Aucune amélioration évidente du mapping détectée")

def main():
    """
    Fonction principale d'analyse
    """
    fichier_excel = "import2-26Sept-2025 Clean.xlsx"
    
    if not os.path.exists(fichier_excel):
        print(f"❌ Fichier Excel non trouvé: {fichier_excel}")
        return
    
    # Analyser la structure Excel
    df = analyser_structure_excel(fichier_excel)
    if df is None:
        return
    
    # Analyser le modèle Django
    champs_modele = analyser_modele_site()
    
    # Comparer Excel et modèle
    mapping_actuel, colonnes_non_mappees, champs_non_mappes = comparer_excel_modele(df, champs_modele)
    
    # Générer des suggestions d'amélioration
    generer_mapping_ameliore(df, champs_modele, colonnes_non_mappees, champs_non_mappes)
    
    print(f"\n🎉 ANALYSE TERMINÉE")
    print(f"   📊 {len(df.columns)} colonnes Excel analysées")
    print(f"   🏗️ {len(champs_modele)} champs modèle analysés")
    print(f"   🔗 {len(mapping_actuel)} mappings actuels")
    print(f"   📝 {len(colonnes_non_mappees)} colonnes non mappées")
    print(f"   🔧 {len(champs_non_mappes)} champs non utilisés")

if __name__ == "__main__":
    main()

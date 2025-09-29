#!/usr/bin/env python
"""
Script d'analyse détaillée des colonnes Excel
"""

import pandas as pd
import os

def analyser_colonnes_excel():
    """
    Analyse détaillée de toutes les colonnes du fichier Excel
    """
    print("🔍 ANALYSE DÉTAILLÉE DES COLONNES EXCEL")
    print("="*70)
    
    excel_file = "import2-26Sept-2025 Clean.xlsx"
    
    if not os.path.exists(excel_file):
        print(f"❌ Fichier Excel non trouvé: {excel_file}")
        return
    
    # Charger le fichier Excel
    df = pd.read_excel(excel_file)
    
    print(f"📊 Fichier: {excel_file}")
    print(f"📊 Dimensions: {len(df)} lignes, {len(df.columns)} colonnes")
    
    print(f"\n📋 LISTE COMPLÈTE DES COLONNES:")
    print("-" * 50)
    
    for i, col in enumerate(df.columns, 1):
        non_null = df[col].notna().sum()
        percentage = (non_null / len(df)) * 100
        dtype = df[col].dtype
        
        print(f"{i:2d}. '{col}'")
        print(f"    Rempli: {non_null}/{len(df)} ({percentage:.1f}%)")
        print(f"    Type: {dtype}")
        
        # Échantillon de valeurs non nulles
        sample_values = df[col].dropna().head(3).tolist()
        if sample_values:
            print(f"    Échantillon: {sample_values}")
        print()
    
    print(f"\n💰 RECHERCHE DES CHAMPS FINANCIERS:")
    print("-" * 40)
    
    # Rechercher les colonnes qui pourraient contenir des montants
    financial_keywords = [
        'budget', 'montant', 'prix', 'coût', 'cout', 'factur', 'pay', 'pv',
        'prév', 'prev', 'vente', 'marge', 'bénéfice', 'benefice'
    ]
    
    financial_columns = []
    for col in df.columns:
        col_lower = col.lower()
        for keyword in financial_keywords:
            if keyword in col_lower:
                financial_columns.append(col)
                break
    
    if financial_columns:
        print("Colonnes potentiellement financières trouvées:")
        for col in financial_columns:
            non_null = df[col].notna().sum()
            percentage = (non_null / len(df)) * 100
            sample = df[col].dropna().head(3).tolist()
            print(f"   '{col}': {non_null}/{len(df)} ({percentage:.1f}%) - {sample}")
    else:
        print("❌ Aucune colonne financière évidente trouvée")
    
    print(f"\n🌍 RECHERCHE DES COORDONNÉES GPS:")
    print("-" * 40)
    
    # Rechercher les colonnes GPS
    gps_keywords = ['lat', 'lng', 'lon', 'coord', 'gps', 'x', 'y']
    
    gps_columns = []
    for col in df.columns:
        col_lower = col.lower()
        for keyword in gps_keywords:
            if keyword in col_lower:
                gps_columns.append(col)
                break
    
    if gps_columns:
        print("Colonnes potentiellement GPS trouvées:")
        for col in gps_columns:
            non_null = df[col].notna().sum()
            percentage = (non_null / len(df)) * 100
            sample = df[col].dropna().head(3).tolist()
            print(f"   '{col}': {non_null}/{len(df)} ({percentage:.1f}%) - {sample}")
    else:
        print("❌ Aucune colonne GPS évidente trouvée")
    
    print(f"\n📅 RECHERCHE DES COLONNES DE DATES:")
    print("-" * 40)
    
    # Rechercher les colonnes de dates
    date_keywords = [
        'date', 'début', 'debut', 'fin', 'gc', 'raccord', 'hydraul', 'rejet',
        'mise', 'service', 'eau', 'réception', 'reception', 'pv', 'elec'
    ]
    
    date_columns = []
    for col in df.columns:
        col_lower = col.lower()
        for keyword in date_keywords:
            if keyword in col_lower:
                date_columns.append(col)
                break
    
    if date_columns:
        print("Colonnes potentiellement de dates trouvées:")
        for col in date_columns:
            non_null = df[col].notna().sum()
            percentage = (non_null / len(df)) * 100
            dtype = df[col].dtype
            sample = df[col].dropna().head(2).tolist()
            print(f"   '{col}': {non_null}/{len(df)} ({percentage:.1f}%) - Type: {dtype} - {sample}")
    
    print(f"\n🔧 RECOMMANDATIONS DE MAPPING:")
    print("-" * 40)
    
    # Mapping recommandé basé sur l'analyse
    mapping_recommendations = {}
    
    for col in df.columns:
        col_lower = col.lower().replace(' ', '_').replace('/', '_').replace('\'', '')
        
        # Recommandations spécifiques
        if 'budget' in col_lower and 'prév' in col_lower:
            mapping_recommendations[col] = 'budget_previsionnel'
        elif 'capacité' in col_lower:
            mapping_recommendations[col] = 'capacite_en_lps'
        elif col_lower == 'statut':
            mapping_recommendations[col] = 'statut'
        elif 'région' in col_lower or 'region' in col_lower:
            mapping_recommendations[col] = 'region'
        elif 'province' in col_lower:
            mapping_recommendations[col] = 'province'
        elif 'code' in col_lower and 'station' in col_lower:
            mapping_recommendations[col] = 'code_station'
        elif 'libellé' in col_lower or 'libelle' in col_lower:
            mapping_recommendations[col] = 'libelle'
        elif 'avancement' in col_lower:
            mapping_recommendations[col] = 'avancement'
        elif 'pv' in col_lower and 'prév' in col_lower:
            mapping_recommendations[col] = 'pv_prevue'  # Prix de vente prévu
    
    if mapping_recommendations:
        print("Mapping recommandé:")
        for excel_col, django_field in mapping_recommendations.items():
            print(f"   '{excel_col}' → '{django_field}'")
    
    print(f"\n📊 RÉSUMÉ DE L'ANALYSE:")
    print("-" * 30)
    print(f"✅ Total colonnes analysées: {len(df.columns)}")
    print(f"💰 Colonnes financières potentielles: {len(financial_columns)}")
    print(f"🌍 Colonnes GPS potentielles: {len(gps_columns)}")
    print(f"📅 Colonnes de dates potentielles: {len(date_columns)}")
    print(f"🔧 Mappings recommandés: {len(mapping_recommendations)}")

if __name__ == "__main__":
    analyser_colonnes_excel()

#!/usr/bin/env python
"""
Diagnostic des erreurs d'importation des sites
"""
import os
import sys
import django

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'station_followup.settings')
django.setup()

from import_export.services import SiteImportService
import openpyxl
from datetime import datetime

def analyze_current_mapping():
    """Analyse le mapping actuel dans le service"""
    print("=== ANALYSE DU MAPPING ACTUEL DANS LE SERVICE ===")
    
    # Mapping par défaut du service
    current_mapping = {
        'Région': 'region',
        'Province': 'province',
        'Libellé': 'libelle',
        'Type_de_traitement': 'type_traitement',
        'Capacité_en_l/s': 'capacite_lps',
        'Date_d\'OS': 'date_debut_contractuelle',
        'Date_de_Fin_Contractuelle': 'date_fin_contractuelle',
        'Chef_de_Projet': 'chef_projet',
        'Responsable_Travaux': 'responsable_site',
        'Commentaires': 'commentaires',
    }
    
    print("Mapping actuel dans SiteImportService.DEFAULT_MAPPING:")
    for excel_col, site_field in current_mapping.items():
        print(f"  '{excel_col}' -> '{site_field}'")
    
    return current_mapping

def analyze_excel_vs_mapping():
    """Compare les colonnes Excel avec le mapping actuel"""
    print("\n=== COMPARAISON EXCEL VS MAPPING ACTUEL ===")
    
    # Lire les colonnes Excel
    try:
        file_path = 'import2-26Sept-2025 Clean.xlsx'
        wb = openpyxl.load_workbook(file_path, data_only=True)
        ws = wb.active
        
        excel_columns = []
        for col in range(1, ws.max_column + 1):
            cell_value = ws.cell(row=1, column=col).value
            header = str(cell_value) if cell_value else f'Col_{col}'
            excel_columns.append(header)
        
        wb.close()
        
        # Mapping actuel du service
        service_mapping = SiteImportService.DEFAULT_MAPPING
        
        print(f"Colonnes dans Excel: {len(excel_columns)}")
        print(f"Colonnes dans mapping service: {len(service_mapping)}")
        
        print("\nCOLONNES EXCEL PRÉSENTES:")
        mapped_count = 0
        for col in excel_columns:
            if col in service_mapping:
                print(f"  ✓ {col} (mappé vers {service_mapping[col]})")
                mapped_count += 1
            else:
                print(f"  ✗ {col} (NON MAPPÉ)")
        
        print(f"\nRÉSUMÉ: {mapped_count}/{len(excel_columns)} colonnes mappées")
        
        print("\nCOLONNES DU SERVICE NON PRÉSENTES DANS EXCEL:")
        for service_col in service_mapping.keys():
            if service_col not in excel_columns:
                print(f"  - {service_col}")
        
        return excel_columns, service_mapping
        
    except Exception as e:
        print(f"Erreur: {e}")
        return [], {}

def analyze_field_name_errors():
    """Analyse les erreurs de noms de champs"""
    print("\n=== ANALYSE DES ERREURS DE NOMS DE CHAMPS ===")
    
    # Erreurs identifiées dans le service
    field_errors = {
        'type_traitement': 'type_de_traitement',  # Service utilise le mauvais nom
        'capacite_lps': 'capacite_en_lps',        # Service utilise le mauvais nom
        'chef_projet': 'chef_de_projet',          # Service utilise le mauvais nom
        'responsable_site': 'responsable_travaux', # Service utilise le mauvais nom
        'date_debut_contractuelle': 'date_dos',   # Mapping incorrect pour Date_d'OS
    }
    
    print("ERREURS DE NOMS DE CHAMPS DANS LE SERVICE:")
    for wrong_name, correct_name in field_errors.items():
        print(f"  ✗ Service utilise '{wrong_name}' au lieu de '{correct_name}'")
    
    return field_errors

def analyze_missing_required_fields():
    """Analyse les champs obligatoires manquants"""
    print("\n=== CHAMPS OBLIGATOIRES MANQUANTS ===")
    
    missing_required = [
        'avancement',      # IntegerField, default=0
        'montant_facture', # DecimalField, default=0
        'montant_paye',    # DecimalField, default=0
        'is_active',       # BooleanField, default=True
    ]
    
    print("Champs obligatoires qui doivent avoir des valeurs par défaut:")
    for field in missing_required:
        print(f"  - {field}")
    
    return missing_required

def analyze_date_conversion_issues():
    """Analyse les problèmes de conversion de dates"""
    print("\n=== ANALYSE DES PROBLÈMES DE DATES ===")
    
    try:
        file_path = 'import2-26Sept-2025 Clean.xlsx'
        wb = openpyxl.load_workbook(file_path, data_only=True)
        ws = wb.active
        
        # Colonnes de dates à analyser
        date_columns = {
            'Date_d\'OS': 10,
            'GC_Début': 15,
            'GC_Fin': 16,
            'Date_de_Fin_Contractuelle': 38
        }
        
        print("FORMATS DE DATES DANS EXCEL:")
        for col_name, col_num in date_columns.items():
            print(f"\n{col_name} (colonne {col_num}):")
            for row_num in range(2, 7):  # Analyser 5 lignes
                cell_value = ws.cell(row=row_num, column=col_num).value
                if cell_value is not None:
                    print(f"  Ligne {row_num}: {cell_value} ({type(cell_value).__name__})")
                    if isinstance(cell_value, datetime):
                        print(f"    -> Déjà au format datetime, pas besoin de conversion")
                        print(f"    -> Format français: {cell_value.strftime('%d/%m/%Y')}")
        
        wb.close()
        
        print("\nPROBLÈME IDENTIFIÉ:")
        print("  ✗ Le service essaie de convertir des dates déjà au format datetime")
        print("  ✗ La fonction _convertir_date() n'est pas optimisée pour les objets datetime Excel")
        
    except Exception as e:
        print(f"Erreur: {e}")

def analyze_boolean_conversion():
    """Analyse les problèmes de conversion des booléens"""
    print("\n=== ANALYSE DES CHAMPS BOOLÉENS ===")
    
    boolean_fields = [
        'Essais_de_pompage',
        'Analyse_de_la_qualité_d\'eau', 
        'Validation_définitive_du_site_par_la_CLS',
        'Risque_de_pénalité'
    ]
    
    try:
        file_path = 'import2-26Sept-2025 Clean.xlsx'
        wb = openpyxl.load_workbook(file_path, data_only=True)
        ws = wb.active
        
        # Trouver les colonnes booléennes
        headers = {}
        for col in range(1, ws.max_column + 1):
            cell_value = ws.cell(row=1, column=col).value
            if cell_value in boolean_fields:
                headers[cell_value] = col
        
        print("VALEURS DES CHAMPS BOOLÉENS:")
        for field_name, col_num in headers.items():
            print(f"\n{field_name}:")
            for row_num in range(2, 7):
                cell_value = ws.cell(row=row_num, column=col_num).value
                print(f"  Ligne {row_num}: {cell_value} ({type(cell_value).__name__})")
        
        wb.close()
        
    except Exception as e:
        print(f"Erreur: {e}")

if __name__ == "__main__":
    print("DIAGNOSTIC DES ERREURS D'IMPORTATION")
    print("=" * 50)
    
    # Analyser le mapping actuel
    current_mapping = analyze_current_mapping()
    
    # Comparer avec Excel
    excel_cols, service_mapping = analyze_excel_vs_mapping()
    
    # Analyser les erreurs de noms de champs
    field_errors = analyze_field_name_errors()
    
    # Analyser les champs obligatoires manquants
    missing_fields = analyze_missing_required_fields()
    
    # Analyser les problèmes de dates
    analyze_date_conversion_issues()
    
    # Analyser les booléens
    analyze_boolean_conversion()
    
    print("\n" + "=" * 50)
    print("RÉSUMÉ DES PROBLÈMES IDENTIFIÉS:")
    print("1. ✗ Mapping obsolète - ne correspond pas aux colonnes Excel")
    print("2. ✗ Noms de champs incorrects dans le service")
    print("3. ✗ Champs obligatoires sans valeurs par défaut")
    print("4. ✗ Conversion de dates inefficace pour objets datetime Excel")
    print("5. ✗ Gestion des valeurs booléennes à vérifier")

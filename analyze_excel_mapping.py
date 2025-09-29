#!/usr/bin/env python
"""
Script d'analyse du mapping entre le fichier Excel et le modèle Site
"""
import os
import sys
import django

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'station_followup.settings')
django.setup()

from sites.models import Site
from django.db import models
import openpyxl

def analyze_excel_structure():
    """Analyse la structure du fichier Excel"""
    print("=== ANALYSE DU FICHIER EXCEL ===")
    
    try:
        file_path = 'import2-26Sept-2025 Clean.xlsx'
        wb = openpyxl.load_workbook(file_path, data_only=True)
        ws = wb.active
        
        print(f"Feuille: {ws.title}")
        print(f"Dimensions: {ws.max_row} lignes x {ws.max_column} colonnes")
        
        # Lire les en-têtes
        excel_columns = []
        for col in range(1, ws.max_column + 1):
            cell_value = ws.cell(row=1, column=col).value
            header = str(cell_value) if cell_value else f'Col_{col}'
            excel_columns.append(header)
        
        print(f"\nColonnes Excel ({len(excel_columns)}):")
        for i, col in enumerate(excel_columns, 1):
            print(f"{i:2d}. {col}")
        
        wb.close()
        return excel_columns
        
    except Exception as e:
        print(f"Erreur lors de l'analyse Excel: {e}")
        return []

def analyze_site_model():
    """Analyse le modèle Site Django"""
    print("\n=== ANALYSE DU MODÈLE SITE ===")
    
    # Obtenir tous les champs du modèle Site
    site_fields = {}
    
    for field in Site._meta.get_fields():
        if hasattr(field, 'name'):
            field_info = {
                'name': field.name,
                'type': type(field).__name__,
                'null': getattr(field, 'null', False),
                'blank': getattr(field, 'blank', False),
                'max_length': getattr(field, 'max_length', None),
                'verbose_name': getattr(field, 'verbose_name', field.name),
                'choices': getattr(field, 'choices', None)
            }
            site_fields[field.name] = field_info
    
    print(f"Champs du modèle Site ({len(site_fields)}):")
    
    # Grouper par catégories
    required_fields = []
    optional_fields = []
    date_fields = []
    choice_fields = []
    
    for name, info in site_fields.items():
        if info['type'] == 'DateField':
            date_fields.append((name, info))
        elif info['choices']:
            choice_fields.append((name, info))
        elif not info['null'] and not info['blank']:
            required_fields.append((name, info))
        else:
            optional_fields.append((name, info))
    
    print(f"\nChamps OBLIGATOIRES ({len(required_fields)}):")
    for name, info in required_fields:
        print(f"  - {name} ({info['type']}) - {info['verbose_name']}")
    
    print(f"\nChamps de DATES ({len(date_fields)}):")
    for name, info in date_fields:
        null_blank = "NULL/BLANK" if info['null'] and info['blank'] else "REQUIRED"
        print(f"  - {name} ({null_blank}) - {info['verbose_name']}")
    
    print(f"\nChamps avec CHOIX ({len(choice_fields)}):")
    for name, info in choice_fields:
        print(f"  - {name} - {info['verbose_name']}")
        if info['choices']:
            for choice_value, choice_label in info['choices'][:3]:  # Afficher les 3 premiers
                print(f"    * {choice_value}: {choice_label}")
    
    return site_fields

def create_mapping_analysis(excel_columns, site_fields):
    """Crée l'analyse du mapping"""
    print("\n=== ANALYSE DU MAPPING ===")
    
    # Mapping suggéré basé sur les noms
    mapping_suggestions = {}
    unmapped_excel = []
    unmapped_site = []
    
    # Correspondances directes ou approximatives
    mapping_rules = {
        'code_station': 'code_station',
        'libelle': 'libelle', 
        'Région': 'region',
        'Province': 'province',
        'Type_de_traitement': 'type_de_traitement',
        'Capacité_en_l/s': 'capacite_en_lps',
        'latitude': 'latitude',
        'longitude': 'longitude',
        'statut': 'statut',
        'Date_d\'OS': 'date_dos',
        'Date_dernier_Forage': 'date_dernier_forage',
        'Essais_de_pompage': 'essais_de_pompage',
        'Analyse_de_la_qualité_d\'eau': 'analyse_de_la_qualite_deau',
        'Validation_définitive_du_site_par_la_CLS': 'validation_definitive_du_site_par_la_cls',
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
        'Situation_forage': 'situation_forage',
        'Commentaires': 'commentaires',
        'Réception_provisoire': 'reception_provisoire',
        'Chef_de_Projet': 'chef_de_projet',
        'Responsable_Travaux': 'responsable_travaux',
        'PV_prévue': 'pv_prevue',
        'Date_de_Fin_Contractuelle': 'date_de_fin_contractuelle',
        'Date_de_fin_prévue': 'date_de_fin_prevue',
        'Délai_globale': 'delai_globale',
        'Dépassement': 'depassement',
        'Risque_de_pénalité': 'risque_de_penalite',
        'Criticité': 'criticite'
    }
    
    print("CORRESPONDANCES TROUVÉES:")
    for excel_col in excel_columns:
        if excel_col in mapping_rules:
            site_field = mapping_rules[excel_col]
            if site_field in site_fields:
                mapping_suggestions[excel_col] = site_field
                field_info = site_fields[site_field]
                required = "REQUIS" if not field_info['null'] and not field_info['blank'] else "OPTIONNEL"
                print(f"  ✓ {excel_col} -> {site_field} ({field_info['type']}, {required})")
            else:
                print(f"  ✗ {excel_col} -> {site_field} (CHAMP INEXISTANT)")
        else:
            unmapped_excel.append(excel_col)
    
    print(f"\nCOLONNES EXCEL NON MAPPÉES ({len(unmapped_excel)}):")
    for col in unmapped_excel:
        print(f"  - {col}")
    
    # Champs du modèle non couverts
    mapped_site_fields = set(mapping_suggestions.values())
    for field_name, field_info in site_fields.items():
        if field_name not in mapped_site_fields and not field_info['null'] and not field_info['blank']:
            unmapped_site.append(field_name)
    
    print(f"\nCHAMPS OBLIGATOIRES DU MODÈLE NON COUVERTS ({len(unmapped_site)}):")
    for field in unmapped_site:
        field_info = site_fields[field]
        print(f"  - {field} ({field_info['type']}) - {field_info['verbose_name']}")
    
    return mapping_suggestions, unmapped_excel, unmapped_site

if __name__ == "__main__":
    print("ANALYSE DU MAPPING EXCEL -> MODÈLE SITE")
    print("=" * 50)
    
    # Analyser le fichier Excel
    excel_columns = analyze_excel_structure()
    
    # Analyser le modèle Site
    site_fields = analyze_site_model()
    
    # Créer l'analyse du mapping
    mapping, unmapped_excel, unmapped_site = create_mapping_analysis(excel_columns, site_fields)
    
    print(f"\n=== RÉSUMÉ ===")
    print(f"Colonnes Excel: {len(excel_columns)}")
    print(f"Champs modèle Site: {len(site_fields)}")
    print(f"Correspondances trouvées: {len(mapping)}")
    print(f"Colonnes Excel non mappées: {len(unmapped_excel)}")
    print(f"Champs obligatoires non couverts: {len(unmapped_site)}")
    
    if unmapped_site:
        print(f"\n⚠️  ATTENTION: {len(unmapped_site)} champs obligatoires ne sont pas couverts!")
        print("Ces champs devront avoir des valeurs par défaut ou être rendus optionnels.")

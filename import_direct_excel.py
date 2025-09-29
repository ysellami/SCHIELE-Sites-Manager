#!/usr/bin/env python
"""
Script d'import direct du fichier Excel corrigé
"""

import os
import sys
import django

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'station_followup.settings')
django.setup()

from sites.models import Site
from analytics.kpi_calculator import KPICalculator
import pandas as pd
from decimal import Decimal, InvalidOperation
from datetime import datetime
from django.db import transaction

def importer_excel_direct():
    """
    Import direct du fichier Excel corrigé
    """
    print("📥 IMPORT DIRECT DU FICHIER EXCEL CORRIGÉ")
    print("="*70)
    
    excel_file = "import2-26Sept-2025 Clean_CORRIGE.xlsx"
    
    if not os.path.exists(excel_file):
        print(f"❌ Fichier Excel non trouvé: {excel_file}")
        return False
    
    # Charger le fichier Excel
    df = pd.read_excel(excel_file)
    print(f"📊 Fichier chargé: {len(df)} lignes, {len(df.columns)} colonnes")
    
    # Mapping des statuts
    statut_mapping = {
        'MEE': 'mise_en_eau',
        'Livré': 'livre',
        'Non Défini': 'en_preparation',
        'MES': 'mise_en_service',
        'RP en Cours': 'en_execution',
        'RP': 'receptionne',
        'Bloqué': 'bloque',
        'En cours': 'en_execution',
        'En préparation': 'en_preparation'
    }
    
    sites_crees = 0
    erreurs = []
    
    with transaction.atomic():
        for index, row in df.iterrows():
            try:
                ligne_num = index + 1
                
                # Extraire les champs de base
                site_data = {
                    'region': str(row.get('Région', '')).strip(),
                    'code_station': str(row.get('code_station', '')).strip(),
                    'province': str(row.get('Province', '')).strip(),
                    'libelle': str(row.get('libelle', '')).strip(),
                    'type_de_traitement': str(row.get('Type_de_traitement', '')).strip(),
                }
                
                # Capacité
                capacite_raw = row.get('Capacité_en_l/s', 0)
                try:
                    if pd.notna(capacite_raw):
                        site_data['capacite_en_lps'] = Decimal(str(capacite_raw))
                    else:
                        site_data['capacite_en_lps'] = Decimal('0.00')
                except (InvalidOperation, ValueError):
                    site_data['capacite_en_lps'] = Decimal('0.00')
                
                # Statut
                statut_raw = str(row.get('statut', '')).strip()
                site_data['statut'] = statut_mapping.get(statut_raw, 'en_preparation')
                
                # Géolocalisation
                if pd.notna(row.get('latitude')):
                    try:
                        site_data['latitude'] = Decimal(str(row.get('latitude')).replace(',', '.'))
                    except (InvalidOperation, ValueError):
                        pass
                
                if pd.notna(row.get('longitude')):
                    try:
                        site_data['longitude'] = Decimal(str(row.get('longitude')).replace(',', '.'))
                    except (InvalidOperation, ValueError):
                        pass
                
                # Responsables
                if pd.notna(row.get('Chef_de_Projet')):
                    site_data['chef_de_projet'] = str(row.get('Chef_de_Projet')).strip()
                
                if pd.notna(row.get('Responsable_Travaux')):
                    site_data['responsable_travaux'] = str(row.get('Responsable_Travaux')).strip()
                
                # Prix de vente prévu
                if pd.notna(row.get('PV_prévue')):
                    try:
                        pv_raw = str(row.get('PV_prévue')).replace(',', '.')
                        site_data['pv_prevue'] = Decimal(pv_raw)
                    except (InvalidOperation, ValueError):
                        pass
                
                # Autres champs texte
                champs_texte = [
                    ('Situation_forage', 'situation_forage'),
                    ('Commentaires', 'commentaires')
                ]

                for excel_col, django_field in champs_texte:
                    if pd.notna(row.get(excel_col)):
                        site_data[django_field] = str(row.get(excel_col)).strip()

                # Champs booléens (convertir texte en booléen)
                champs_booleens = [
                    ('Essais_de_pompage', 'essais_de_pompage'),
                    ('Analyse_de_la_qualité_d\'eau', 'analyse_de_la_qualite_deau'),
                    ('Validation_définitive_du_site_par_la_CLS', 'validation_definitive_du_site_par_la_cls')
                ]

                for excel_col, django_field in champs_booleens:
                    if pd.notna(row.get(excel_col)):
                        valeur_str = str(row.get(excel_col)).strip().lower()
                        # Convertir en booléen
                        site_data[django_field] = valeur_str in ['oui', 'yes', 'true', '1', 'fait', 'ok', 'validé']
                
                # Traitement des dates
                colonnes_dates = [
                    ('Date_d\'OS', 'date_dos'),
                    ('Date_dernier_Forage', 'date_dernier_forage'),
                    ('GC_Début', 'gc_debut'),
                    ('GC_Fin', 'gc_fin'),
                    ('Raccordement_EB_Début', 'raccordement_eb_debut'),
                    ('Raccordement_EB_Fin', 'raccordement_eb_fin'),
                    ('Hydraulique_interne_Début', 'hydraulique_interne_debut'),
                    ('Hydraulique_interne_Fin', 'hydraulique_interne_fin'),
                    ('Raccordement_ET_Début', 'raccordement_et_debut'),
                    ('Raccordement_ET_Fin', 'raccordement_et_fin'),
                    ('Rejet_Début', 'rejet_debut'),
                    ('Rejet_Fin', 'rejet_fin'),
                    ('Réception_devis_Raccord_Elec', 'reception_devis_raccord_elec'),
                    ('Raccord_Elec_Début', 'raccord_elec_debut'),
                    ('Raccord_Elec_Fin', 'raccord_elec_fin'),
                    ('Raccord_Elec_Pose_Compteur', 'raccord_elec_pose_compteur'),
                    ('Mise_En_Service_Début', 'mise_en_service_debut'),
                    ('Mise_En_Service_Fin', 'mise_en_service_fin'),
                    ('Mise_En_Eau', 'mise_en_eau'),
                    ('Réception_provisoire', 'reception_provisoire'),
                    ('Date_de_Fin_Contractuelle', 'date_de_fin_contractuelle'),
                    ('Date_de_fin_prévue', 'date_de_fin_prevue')
                ]
                
                for excel_col, django_field in colonnes_dates:
                    valeur_date = row.get(excel_col)
                    if pd.notna(valeur_date):
                        date_convertie = convertir_date_francaise(valeur_date)
                        if date_convertie:
                            site_data[django_field] = date_convertie
                
                # Champs numériques
                champs_numeriques = [
                    ('Délai_globale', 'delai_globale'),
                    ('Dépassement', 'depassement')
                ]

                for excel_col, django_field in champs_numeriques:
                    if pd.notna(row.get(excel_col)):
                        try:
                            valeur = int(float(str(row.get(excel_col)).replace(',', '.')))
                            site_data[django_field] = valeur
                        except (ValueError, TypeError):
                            pass

                # Champs booléens pour risques
                if pd.notna(row.get('Risque_de_pénalité')):
                    valeur_str = str(row.get('Risque_de_pénalité')).strip().lower()
                    site_data['risque_de_penalite'] = valeur_str in ['oui', 'yes', 'true', '1', 'élevé', 'eleve']

                # Criticité
                if pd.notna(row.get('Criticité')):
                    criticite_val = str(row.get('Criticité')).strip().lower()
                    # Mapper les valeurs de criticité
                    criticite_mapping = {
                        'faible': 'faible',
                        'moyenne': 'moyenne',
                        'élevée': 'elevee',
                        'elevee': 'elevee',
                        'critique': 'critique'
                    }
                    site_data['criticite'] = criticite_mapping.get(criticite_val, 'moyenne')
                
                # Vérifier les champs requis
                if not all([site_data['region'], site_data['code_station'],
                           site_data['province'], site_data['libelle']]):
                    erreurs.append(f"Ligne {ligne_num}: Champs requis manquants")
                    continue
                
                # Créer le site
                site = Site.objects.create(**site_data)
                sites_crees += 1
                
                if sites_crees % 10 == 0:
                    print(f"   ✅ {sites_crees} sites créés...")
                
            except Exception as e:
                erreurs.append(f"Ligne {ligne_num}: {str(e)}")
                continue
    
    # Résultats
    print(f"\n📊 RÉSULTATS DE L'IMPORT:")
    print(f"   Sites créés: {sites_crees}")
    print(f"   Erreurs: {len(erreurs)}")
    
    if erreurs:
        print(f"\n❌ ERREURS DÉTECTÉES:")
        for erreur in erreurs[:5]:  # Afficher les 5 premières
            print(f"   • {erreur}")
        if len(erreurs) > 5:
            print(f"   ... et {len(erreurs) - 5} autres erreurs")
    
    # Recalculer les KPI
    if sites_crees > 0:
        print(f"\n🔄 RECALCUL DES KPI...")
        try:
            calculator = KPICalculator()
            kpi_result = calculator.calculate_all_kpis(triggered_by="import_direct")
            print(f"   ✅ {kpi_result['kpis_calculated']} KPI recalculés")
        except Exception as e:
            print(f"   ❌ Erreur KPI: {e}")
    
    return sites_crees > 0 and len(erreurs) == 0

def convertir_date_francaise(valeur_date):
    """
    Convertit une date française en objet date Python
    """
    if pd.isna(valeur_date):
        return None
    
    if isinstance(valeur_date, str):
        valeur_date = valeur_date.strip()
        if not valeur_date:
            return None
        
        # Formats français
        formats = ['%d/%m/%Y', '%d-%m-%Y', '%Y-%m-%d']
        
        for fmt in formats:
            try:
                return datetime.strptime(valeur_date, fmt).date()
            except ValueError:
                continue
    
    # Si c'est déjà un objet datetime
    if hasattr(valeur_date, 'date'):
        return valeur_date.date()
    
    return None

def main():
    """
    Fonction principale
    """
    print("📥 IMPORT DIRECT DU FICHIER EXCEL")
    print("="*80)
    
    # Vérifier que la table est vide
    sites_existants = Site.objects.count()
    if sites_existants > 0:
        print(f"⚠️ ATTENTION: {sites_existants} sites existent déjà")
        confirmation = input("Continuer l'import ? (OUI/non): ")
        if confirmation.upper() != 'OUI':
            print("❌ Import annulé")
            return False
    
    # Lancer l'import
    success = importer_excel_direct()
    
    if success:
        print(f"\n🎉 IMPORT RÉUSSI !")
        print(f"✅ Tous les sites ont été importés sans erreur")
        print(f"✅ KPI recalculés automatiquement")
        print(f"\n📋 PROCHAINES ÉTAPES:")
        print(f"1. Vérifier le dashboard: http://127.0.0.1:8000/")
        print(f"2. Valider avec: python validation_systeme_complet.py")
    else:
        print(f"\n❌ IMPORT ÉCHOUÉ")
        print(f"Vérifiez les erreurs ci-dessus")
    
    return success

if __name__ == "__main__":
    main()

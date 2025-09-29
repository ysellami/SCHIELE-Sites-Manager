#!/usr/bin/env python
"""
Script de vérification spécialisé pour l'import des dates Excel
Vérifie site par site que toutes les dates sont correctement importées
"""

import os
import sys
import django
from datetime import datetime, date
import pandas as pd
from decimal import Decimal
import json

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'station_followup.settings')
django.setup()

from sites.models import Site

class DateImportVerifier:
    """
    Vérificateur spécialisé pour l'import des dates Excel
    """
    
    def __init__(self, excel_file_path):
        self.excel_file_path = excel_file_path
        self.df_excel = None
        self.sites_db = None
        self.rapport_dates = {
            'statistiques_globales': {},
            'dates_par_site': {},
            'dates_manquantes': {},
            'dates_incorrectes': {},
            'colonnes_dates_non_mappees': [],
            'recommandations': []
        }
        
        # Mapping spécifique des colonnes de dates Excel vers les champs du modèle Site
        self.date_mapping = {
            # Dates actuellement mappées
            'Date_d\'OS': 'date_dos',
            'GC_Début': 'gc_debut',
            'GC_Fin': 'gc_fin',
            
            # Dates NON mappées mais présentes dans le modèle
            'Date_dernier_Forage': 'date_dernier_forage',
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
            'Date_de_Fin_Contractuelle': 'date_de_fin_contractuelle',
            'Date_de_fin_prévue': 'date_de_fin_prevue',
        }
        
        # Colonnes qui sont des dates dans Excel mais des booléens dans le modèle
        self.date_to_boolean_mapping = {
            'Essais_de_pompage': 'essais_de_pompage',
            'Analyse_de_la_qualité_d\'eau': 'analyse_de_la_qualite_deau',
            'Validation_définitive_du_site_par_la_CLS': 'validation_definitive_du_site_par_la_cls',
        }
    
    def charger_donnees(self):
        """
        Charge les données Excel et de la base de données
        """
        print("🔄 Chargement des données pour vérification des dates...")
        
        try:
            # Charger le fichier Excel
            if not os.path.exists(self.excel_file_path):
                raise FileNotFoundError(f"Fichier Excel non trouvé: {self.excel_file_path}")
            
            self.df_excel = pd.read_excel(self.excel_file_path, engine='openpyxl')
            print(f"   ✅ Excel chargé: {len(self.df_excel)} lignes")
            
            # Identifier les colonnes de dates dans Excel
            colonnes_dates_excel = []
            for col in self.df_excel.columns:
                if any(mot in col.lower() for mot in ['date', 'début', 'fin', 'gc_', 'mise_en', 'raccord', 'reception', 'pv_']):
                    colonnes_dates_excel.append(col)
            
            print(f"   📅 Colonnes de dates identifiées: {len(colonnes_dates_excel)}")
            for col in colonnes_dates_excel:
                non_null = self.df_excel[col].notna().sum()
                print(f"      - {col}: {non_null}/{len(self.df_excel)} rempli ({non_null/len(self.df_excel)*100:.1f}%)")
            
            # Charger les sites de la base de données
            self.sites_db = {site.code_station: site for site in Site.objects.all()}
            print(f"   ✅ Base de données: {len(self.sites_db)} sites")
            
            return True
            
        except Exception as e:
            print(f"   ❌ Erreur lors du chargement: {e}")
            return False
    
    def convertir_date_excel(self, valeur_date):
        """
        Convertit une valeur Excel en date Python
        """
        if pd.isna(valeur_date) or valeur_date == '' or valeur_date is None:
            return None
            
        # Si c'est déjà un datetime pandas
        if isinstance(valeur_date, pd.Timestamp):
            return valeur_date.date()
            
        # Si c'est un datetime Python
        if isinstance(valeur_date, (datetime, date)):
            return valeur_date.date() if isinstance(valeur_date, datetime) else valeur_date
        
        # Si c'est une chaîne
        if isinstance(valeur_date, str):
            valeur_date = valeur_date.strip()
            if not valeur_date:
                return None
                
            # Formats supportés
            formats = ['%d/%m/%Y', '%d-%m-%Y', '%d.%m.%Y', '%Y-%m-%d', '%d/%m/%y']
            for fmt in formats:
                try:
                    return datetime.strptime(valeur_date, fmt).date()
                except ValueError:
                    continue
        
        # Si c'est un nombre (date Excel)
        if isinstance(valeur_date, (int, float)):
            try:
                # Excel stocke les dates comme nombre de jours depuis 1900-01-01
                return pd.to_datetime(valeur_date, origin='1899-12-30', unit='D').date()
            except:
                pass
        
        return None
    
    def verifier_dates_site(self, code_station, row_excel, site_db):
        """
        Vérifie toutes les dates pour un site spécifique
        """
        dates_site = {
            'code_station': code_station,
            'dates_mappees': {},
            'dates_non_mappees': {},
            'dates_boolean': {},
            'erreurs': []
        }
        
        # Vérifier les dates mappées
        for col_excel, champ_db in self.date_mapping.items():
            if col_excel in self.df_excel.columns:
                valeur_excel = row_excel[col_excel]
                date_excel = self.convertir_date_excel(valeur_excel)
                date_db = getattr(site_db, champ_db, None)
                
                est_identique = date_excel == date_db
                
                dates_site['dates_mappees'][col_excel] = {
                    'champ_db': champ_db,
                    'valeur_excel_brute': str(valeur_excel),
                    'date_excel': date_excel,
                    'date_db': date_db,
                    'identique': est_identique,
                    'statut': 'OK' if est_identique else 'DIFFÉRENT' if date_excel and date_db else 'MANQUANT'
                }
                
                if not est_identique:
                    dates_site['erreurs'].append({
                        'colonne': col_excel,
                        'type': 'différence_date',
                        'excel': date_excel,
                        'db': date_db
                    })
        
        # Vérifier les colonnes de dates non mappées
        for col in self.df_excel.columns:
            if col not in self.date_mapping and col not in self.date_to_boolean_mapping:
                if any(mot in col.lower() for mot in ['date', 'début', 'fin', 'gc_', 'mise_en', 'raccord', 'reception', 'pv_']):
                    valeur_excel = row_excel[col]
                    date_excel = self.convertir_date_excel(valeur_excel)
                    
                    dates_site['dates_non_mappees'][col] = {
                        'valeur_excel_brute': str(valeur_excel),
                        'date_excel': date_excel,
                        'statut': 'NON_MAPPÉ'
                    }
        
        # Vérifier les dates converties en booléens
        for col_excel, champ_db in self.date_to_boolean_mapping.items():
            if col_excel in self.df_excel.columns:
                valeur_excel = row_excel[col_excel]
                date_excel = self.convertir_date_excel(valeur_excel)
                boolean_db = getattr(site_db, champ_db, None)
                
                # Logique : si date Excel existe, le booléen devrait être True
                boolean_attendu = date_excel is not None
                
                dates_site['dates_boolean'][col_excel] = {
                    'champ_db': champ_db,
                    'valeur_excel_brute': str(valeur_excel),
                    'date_excel': date_excel,
                    'boolean_db': boolean_db,
                    'boolean_attendu': boolean_attendu,
                    'coherent': boolean_db == boolean_attendu,
                    'statut': 'OK' if boolean_db == boolean_attendu else 'INCOHÉRENT'
                }
        
        return dates_site
    
    def analyser_dates_tous_sites(self):
        """
        Analyse les dates pour tous les sites
        """
        print("\n🔍 Analyse des dates site par site...")
        
        dates_par_site = {}
        statistiques = {
            'total_sites': 0,
            'sites_avec_erreurs_dates': 0,
            'total_dates_mappees': 0,
            'dates_correctes': 0,
            'dates_incorrectes': 0,
            'dates_manquantes': 0,
            'colonnes_non_mappees': set()
        }
        
        for index, row in self.df_excel.iterrows():
            code_station = row.get('code_station', '').strip()
            
            if not code_station or code_station not in self.sites_db:
                continue
            
            site_db = self.sites_db[code_station]
            dates_site = self.verifier_dates_site(code_station, row, site_db)
            dates_par_site[code_station] = dates_site
            
            statistiques['total_sites'] += 1
            
            # Compter les erreurs
            if dates_site['erreurs']:
                statistiques['sites_avec_erreurs_dates'] += 1
            
            # Compter les dates
            for col, info in dates_site['dates_mappees'].items():
                statistiques['total_dates_mappees'] += 1
                if info['statut'] == 'OK':
                    statistiques['dates_correctes'] += 1
                elif info['statut'] == 'DIFFÉRENT':
                    statistiques['dates_incorrectes'] += 1
                elif info['statut'] == 'MANQUANT':
                    statistiques['dates_manquantes'] += 1
            
            # Collecter les colonnes non mappées
            for col in dates_site['dates_non_mappees']:
                statistiques['colonnes_non_mappees'].add(col)
        
        statistiques['colonnes_non_mappees'] = list(statistiques['colonnes_non_mappees'])
        
        self.rapport_dates['dates_par_site'] = dates_par_site
        self.rapport_dates['statistiques_globales'] = statistiques
        
        print(f"   ✅ Analyse terminée pour {statistiques['total_sites']} sites")
        print(f"   📊 Sites avec erreurs de dates: {statistiques['sites_avec_erreurs_dates']}")
        print(f"   📊 Dates correctes: {statistiques['dates_correctes']}")
        print(f"   📊 Dates incorrectes: {statistiques['dates_incorrectes']}")
        print(f"   📊 Dates manquantes: {statistiques['dates_manquantes']}")
    
    def generer_rapport_detaille(self):
        """
        Génère un rapport détaillé des dates
        """
        print("\n" + "="*80)
        print("📅 RAPPORT DÉTAILLÉ DE VÉRIFICATION DES DATES")
        print("="*80)
        
        stats = self.rapport_dates['statistiques_globales']
        
        # Statistiques globales
        print(f"\n📊 STATISTIQUES GLOBALES:")
        print(f"   Total sites analysés: {stats['total_sites']}")
        print(f"   Sites avec erreurs de dates: {stats['sites_avec_erreurs_dates']}")
        print(f"   Total vérifications de dates: {stats['total_dates_mappees']}")
        if stats['total_dates_mappees'] > 0:
            print(f"   Dates correctes: {stats['dates_correctes']} ({stats['dates_correctes']/stats['total_dates_mappees']*100:.1f}%)")
            print(f"   Dates incorrectes: {stats['dates_incorrectes']} ({stats['dates_incorrectes']/stats['total_dates_mappees']*100:.1f}%)")
            print(f"   Dates manquantes: {stats['dates_manquantes']} ({stats['dates_manquantes']/stats['total_dates_mappees']*100:.1f}%)")
        else:
            print(f"   Dates correctes: {stats['dates_correctes']} (0.0%)")
            print(f"   Dates incorrectes: {stats['dates_incorrectes']} (0.0%)")
            print(f"   Dates manquantes: {stats['dates_manquantes']} (0.0%)")
            print("   ⚠️ Aucune donnée à analyser - table des sites vide")
        
        # Colonnes de dates non mappées
        if stats['colonnes_non_mappees']:
            print(f"\n❌ COLONNES DE DATES NON MAPPÉES ({len(stats['colonnes_non_mappees'])}):")
            for col in stats['colonnes_non_mappees']:
                non_null = self.df_excel[col].notna().sum()
                print(f"   📅 {col}: {non_null}/{len(self.df_excel)} rempli ({non_null/len(self.df_excel)*100:.1f}%)")
        
        # Détail par site (limité aux sites avec erreurs)
        sites_avec_erreurs = {k: v for k, v in self.rapport_dates['dates_par_site'].items() if v['erreurs']}
        
        if sites_avec_erreurs:
            print(f"\n⚠️ SITES AVEC ERREURS DE DATES ({len(sites_avec_erreurs)}):")
            
            count = 0
            for code_station, dates_site in sites_avec_erreurs.items():
                if count >= 10:  # Limiter à 10 exemples
                    print(f"   ... et {len(sites_avec_erreurs) - 10} autres sites avec erreurs")
                    break
                
                print(f"\n   🏗️ {code_station}:")
                for erreur in dates_site['erreurs']:
                    print(f"      ❌ {erreur['colonne']}: Excel={erreur['excel']} ≠ DB={erreur['db']}")
                
                count += 1
        
        # Analyse des patterns
        print(f"\n📈 ANALYSE DES PATTERNS:")
        
        # Compter les erreurs par colonne
        erreurs_par_colonne = {}
        for dates_site in self.rapport_dates['dates_par_site'].values():
            for col, info in dates_site['dates_mappees'].items():
                if info['statut'] != 'OK':
                    if col not in erreurs_par_colonne:
                        erreurs_par_colonne[col] = 0
                    erreurs_par_colonne[col] += 1
        
        if erreurs_par_colonne:
            print("   Colonnes les plus problématiques:")
            for col, nb_erreurs in sorted(erreurs_par_colonne.items(), key=lambda x: x[1], reverse=True)[:5]:
                print(f"      - {col}: {nb_erreurs} erreurs")
        
        # Recommandations
        print(f"\n💡 RECOMMANDATIONS:")
        if stats['colonnes_non_mappees']:
            print(f"   1. Mapper {len(stats['colonnes_non_mappees'])} colonnes de dates non mappées")
            print(f"   2. Ajouter ces colonnes au header_mapping dans import_export/views.py")
        
        if stats['dates_incorrectes'] > 0:
            print(f"   3. Corriger {stats['dates_incorrectes']} dates incorrectes")
            print(f"   4. Vérifier la fonction de conversion des dates")
        
        if stats['dates_manquantes'] > 0:
            print(f"   5. Investiguer {stats['dates_manquantes']} dates manquantes")
    
    def sauvegarder_rapport_json(self, fichier_sortie="rapport_dates_import.json"):
        """
        Sauvegarde le rapport en JSON
        """
        try:
            rapport_json = json.dumps(self.rapport_dates, indent=2, default=str, ensure_ascii=False)
            
            with open(fichier_sortie, 'w', encoding='utf-8') as f:
                f.write(rapport_json)
                
            print(f"\n💾 Rapport détaillé sauvegardé: {fichier_sortie}")
            return True
        except Exception as e:
            print(f"\n❌ Erreur sauvegarde: {e}")
            return False
    
    def executer_verification(self):
        """
        Exécute la vérification complète des dates
        """
        print("🚀 VÉRIFICATION DES DATES EXCEL → BASE DE DONNÉES")
        print("="*60)
        
        # Étape 1: Charger les données
        if not self.charger_donnees():
            return False
        
        # Étape 2: Analyser les dates pour tous les sites
        self.analyser_dates_tous_sites()
        
        # Étape 3: Générer le rapport détaillé
        self.generer_rapport_detaille()
        
        # Étape 4: Sauvegarder le rapport
        self.sauvegarder_rapport_json()
        
        return True


def main():
    """
    Fonction principale
    """
    excel_file = "import2-26Sept-2025 Clean.xlsx"
    
    if not os.path.exists(excel_file):
        print(f"❌ Fichier Excel non trouvé: {excel_file}")
        return
    
    # Créer et exécuter le vérificateur
    verifier = DateImportVerifier(excel_file)
    success = verifier.executer_verification()
    
    if success:
        print("\n✅ Vérification des dates terminée avec succès")
        print("📄 Consultez le fichier 'rapport_dates_import.json' pour les détails complets")
    else:
        print("\n❌ Vérification des dates échouée")


if __name__ == "__main__":
    main()

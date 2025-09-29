#!/usr/bin/env python
"""
Script de validation et diagnostic de l'intégrité de l'import Excel des sites
Analyse comparative complète entre fichier Excel et base de données

Usage: python validate_import_integrity.py
"""

import os
import sys
import django
from datetime import datetime, date
import pandas as pd
from decimal import Decimal, InvalidOperation
import json

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'station_followup.settings')
django.setup()

from sites.models import Site
from django.db import models

class ImportIntegrityValidator:
    """
    Validateur d'intégrité pour l'import Excel des sites
    """
    
    def __init__(self, excel_file_path):
        self.excel_file_path = excel_file_path
        self.df_excel = None
        self.sites_db = None
        self.rapport = {
            'statistiques': {},
            'sites_non_importes': [],
            'differences_par_site': {},
            'erreurs_par_type': {},
            'recommandations': []
        }
        
        # Mapping des colonnes Excel vers les champs du modèle Site
        self.column_mapping = {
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
    
    def charger_donnees(self):
        """
        Charge les données Excel et de la base de données
        """
        print("🔄 Chargement des données...")
        
        try:
            # Charger le fichier Excel
            if not os.path.exists(self.excel_file_path):
                raise FileNotFoundError(f"Fichier Excel non trouvé: {self.excel_file_path}")
            
            self.df_excel = pd.read_excel(self.excel_file_path, engine='openpyxl')
            print(f"   ✅ Excel chargé: {len(self.df_excel)} lignes, {len(self.df_excel.columns)} colonnes")
            
            # Charger les sites de la base de données
            self.sites_db = {site.code_station: site for site in Site.objects.all()}
            print(f"   ✅ Base de données: {len(self.sites_db)} sites")
            
            return True
            
        except Exception as e:
            print(f"   ❌ Erreur lors du chargement: {e}")
            return False
    
    def convertir_date_francaise(self, valeur_date):
        """
        Convertit une valeur en date - Compatible avec le format français DD/MM/YYYY
        """
        if pd.isna(valeur_date) or valeur_date == '' or valeur_date is None:
            return None
            
        if isinstance(valeur_date, (datetime, date)):
            return valeur_date.date() if isinstance(valeur_date, datetime) else valeur_date
        
        if isinstance(valeur_date, str):
            # Formats supportés
            formats = ['%d/%m/%Y', '%d-%m-%Y', '%d.%m.%Y', '%Y-%m-%d']
            for fmt in formats:
                try:
                    return datetime.strptime(valeur_date.strip(), fmt).date()
                except ValueError:
                    continue
        
        return None
    
    def convertir_decimal(self, valeur):
        """
        Convertit une valeur en Decimal
        """
        if pd.isna(valeur) or valeur == '' or valeur is None:
            return None
            
        try:
            if isinstance(valeur, str):
                # Nettoyer la chaîne
                valeur = valeur.replace(',', '.').replace(' ', '').strip()
                if valeur == '':
                    return None
            return Decimal(str(valeur))
        except (InvalidOperation, ValueError):
            return None
    
    def comparer_valeurs(self, valeur_excel, valeur_db, type_champ):
        """
        Compare deux valeurs selon leur type
        """
        # Normaliser les valeurs None/NaN
        if pd.isna(valeur_excel) or valeur_excel == '' or valeur_excel is None:
            valeur_excel = None
        if valeur_db == '' or valeur_db is None:
            valeur_db = None
            
        # Si les deux sont None/vides, c'est égal
        if valeur_excel is None and valeur_db is None:
            return True, None, None
            
        # Comparaison selon le type
        if type_champ == 'date':
            date_excel = self.convertir_date_francaise(valeur_excel)
            date_db = valeur_db
            return date_excel == date_db, date_excel, date_db
            
        elif type_champ == 'decimal':
            decimal_excel = self.convertir_decimal(valeur_excel)
            decimal_db = valeur_db
            # Comparaison avec tolérance pour les décimaux
            if decimal_excel is not None and decimal_db is not None:
                return abs(decimal_excel - decimal_db) < Decimal('0.01'), decimal_excel, decimal_db
            return decimal_excel == decimal_db, decimal_excel, decimal_db
            
        elif type_champ == 'integer':
            try:
                int_excel = int(float(valeur_excel)) if valeur_excel is not None else None
                int_db = valeur_db
                return int_excel == int_db, int_excel, int_db
            except (ValueError, TypeError):
                return False, valeur_excel, valeur_db
                
        else:  # string
            str_excel = str(valeur_excel).strip() if valeur_excel is not None else None
            str_db = str(valeur_db).strip() if valeur_db is not None else None
            return str_excel == str_db, str_excel, str_db
    
    def detecter_type_champ(self, nom_champ):
        """
        Détecte le type d'un champ du modèle Site
        """
        if nom_champ in ['date_dos', 'date_de_fin_contractuelle', 'gc_debut', 'gc_fin']:
            return 'date'
        elif nom_champ in ['capacite_en_lps', 'latitude', 'longitude', 'budget_previsionnel', 'montant_facture', 'montant_paye']:
            return 'decimal'
        elif nom_champ in ['avancement']:
            return 'integer'
        else:
            return 'string'
    
    def analyser_correspondances(self):
        """
        Analyse les correspondances entre Excel et base de données
        """
        print("\n🔍 Analyse des correspondances...")
        
        sites_non_importes = []
        differences_par_site = {}
        erreurs_par_type = {}
        
        for index, row in self.df_excel.iterrows():
            code_station = row.get('Code Station', '').strip()
            
            if not code_station:
                continue
                
            # Vérifier si le site existe dans la base
            if code_station not in self.sites_db:
                sites_non_importes.append({
                    'ligne_excel': index + 2,
                    'code_station': code_station,
                    'libelle': row.get('Libellé', ''),
                    'region': row.get('Région', '')
                })
                continue
            
            # Comparer champ par champ
            site_db = self.sites_db[code_station]
            differences = {}
            
            for col_excel, champ_db in self.column_mapping.items():
                if col_excel not in self.df_excel.columns:
                    continue
                    
                valeur_excel = row[col_excel]
                valeur_db = getattr(site_db, champ_db, None)
                type_champ = self.detecter_type_champ(champ_db)
                
                est_egal, val_excel_norm, val_db_norm = self.comparer_valeurs(
                    valeur_excel, valeur_db, type_champ
                )
                
                if not est_egal:
                    differences[champ_db] = {
                        'colonne_excel': col_excel,
                        'valeur_excel': val_excel_norm,
                        'valeur_db': val_db_norm,
                        'type': type_champ
                    }
                    
                    # Compter les erreurs par type
                    if type_champ not in erreurs_par_type:
                        erreurs_par_type[type_champ] = 0
                    erreurs_par_type[type_champ] += 1
            
            if differences:
                differences_par_site[code_station] = {
                    'ligne_excel': index + 2,
                    'differences': differences
                }
        
        # Stocker les résultats
        self.rapport['sites_non_importes'] = sites_non_importes
        self.rapport['differences_par_site'] = differences_par_site
        self.rapport['erreurs_par_type'] = erreurs_par_type
        
        print(f"   ✅ Analyse terminée")
        print(f"   📊 Sites non importés: {len(sites_non_importes)}")
        print(f"   📊 Sites avec différences: {len(differences_par_site)}")
    
    def calculer_statistiques(self):
        """
        Calcule les statistiques globales
        """
        total_excel = len(self.df_excel)
        sites_non_importes = len(self.rapport['sites_non_importes'])
        sites_avec_differences = len(self.rapport['differences_par_site'])
        sites_parfaits = total_excel - sites_non_importes - sites_avec_differences
        
        taux_import = ((total_excel - sites_non_importes) / total_excel * 100) if total_excel > 0 else 0
        taux_integrite = (sites_parfaits / total_excel * 100) if total_excel > 0 else 0
        
        self.rapport['statistiques'] = {
            'total_sites_excel': total_excel,
            'sites_non_importes': sites_non_importes,
            'sites_avec_differences': sites_avec_differences,
            'sites_parfaits': sites_parfaits,
            'taux_import': round(taux_import, 2),
            'taux_integrite': round(taux_integrite, 2),
            'total_differences': sum(len(site['differences']) for site in self.rapport['differences_par_site'].values())
        }

    def generer_recommandations(self):
        """
        Génère des recommandations basées sur l'analyse
        """
        recommandations = []

        # Analyser les patterns d'erreurs
        erreurs_par_type = self.rapport['erreurs_par_type']

        if erreurs_par_type.get('date', 0) > 0:
            recommandations.append({
                'type': 'Dates',
                'probleme': f"{erreurs_par_type['date']} erreurs de format de date détectées",
                'solution': "Améliorer la fonction _convertir_date_francaise() pour gérer plus de formats",
                'code_suggestion': """
# Dans import_export/views.py, améliorer la fonction:
def _convertir_date_francaise(valeur_date):
    formats = [
        '%d/%m/%Y', '%d-%m-%Y', '%d.%m.%Y',
        '%Y-%m-%d', '%d/%m/%y', '%d-%m-%y'
    ]
    # Ajouter gestion des dates Excel numériques
    if isinstance(valeur_date, (int, float)):
        return pd.to_datetime(valeur_date, origin='1899-12-30', unit='D').date()
"""
            })

        if erreurs_par_type.get('decimal', 0) > 0:
            recommandations.append({
                'type': 'Nombres décimaux',
                'probleme': f"{erreurs_par_type['decimal']} erreurs de conversion numérique",
                'solution': "Améliorer la gestion des formats numériques français",
                'code_suggestion': """
# Améliorer la conversion des nombres:
def convertir_nombre_francais(valeur):
    if isinstance(valeur, str):
        valeur = valeur.replace(',', '.').replace(' ', '').strip()
    return Decimal(str(valeur)) if valeur else None
"""
            })

        if len(self.rapport['sites_non_importes']) > 0:
            recommandations.append({
                'type': 'Sites non importés',
                'probleme': f"{len(self.rapport['sites_non_importes'])} sites non importés",
                'solution': "Vérifier les codes station et la logique d'import",
                'code_suggestion': """
# Ajouter logging détaillé dans simple_excel_import():
logger.info(f"Tentative d'import site: {code_station}")
if not code_station:
    logger.warning(f"Ligne {index}: Code station vide")
"""
            })

        # Analyser les colonnes les plus problématiques
        colonnes_problematiques = {}
        for site_data in self.rapport['differences_par_site'].values():
            for champ, diff in site_data['differences'].items():
                if champ not in colonnes_problematiques:
                    colonnes_problematiques[champ] = 0
                colonnes_problematiques[champ] += 1

        if colonnes_problematiques:
            top_problemes = sorted(colonnes_problematiques.items(), key=lambda x: x[1], reverse=True)[:3]
            recommandations.append({
                'type': 'Mapping colonnes',
                'probleme': f"Colonnes les plus problématiques: {', '.join([f'{col} ({nb} erreurs)' for col, nb in top_problemes])}",
                'solution': "Revoir le mapping des colonnes Excel vers les champs du modèle",
                'code_suggestion': f"""
# Vérifier le mapping dans header_mapping:
header_mapping = {{
    # Corriger ces mappings problématiques:
    {chr(10).join([f"    '{col}': 'champ_correct'," for col, _ in top_problemes])}
}}
"""
            })

        self.rapport['recommandations'] = recommandations

    def afficher_rapport(self):
        """
        Affiche le rapport de diagnostic complet
        """
        print("\n" + "="*80)
        print("📋 RAPPORT DE DIAGNOSTIC D'INTÉGRITÉ D'IMPORT EXCEL")
        print("="*80)

        # Statistiques globales
        stats = self.rapport['statistiques']
        print(f"\n📊 STATISTIQUES GLOBALES:")
        print(f"   Total sites Excel: {stats['total_sites_excel']}")
        print(f"   Sites non importés: {stats['sites_non_importes']}")
        print(f"   Sites avec différences: {stats['sites_avec_differences']}")
        print(f"   Sites parfaits: {stats['sites_parfaits']}")
        print(f"   Taux d'import: {stats['taux_import']}%")
        print(f"   Taux d'intégrité: {stats['taux_integrite']}%")
        print(f"   Total différences: {stats['total_differences']}")

        # Sites non importés
        if self.rapport['sites_non_importes']:
            print(f"\n❌ SITES NON IMPORTÉS ({len(self.rapport['sites_non_importes'])}):")
            for site in self.rapport['sites_non_importes'][:10]:  # Limiter à 10
                print(f"   Ligne {site['ligne_excel']}: {site['code_station']} - {site['libelle']} ({site['region']})")
            if len(self.rapport['sites_non_importes']) > 10:
                print(f"   ... et {len(self.rapport['sites_non_importes']) - 10} autres")

        # Sites avec différences
        if self.rapport['differences_par_site']:
            print(f"\n⚠️ SITES AVEC DIFFÉRENCES ({len(self.rapport['differences_par_site'])}):")
            count = 0
            for code_station, site_data in self.rapport['differences_par_site'].items():
                if count >= 5:  # Limiter à 5 exemples
                    print(f"   ... et {len(self.rapport['differences_par_site']) - 5} autres sites")
                    break

                print(f"\n   🏗️ {code_station} (ligne {site_data['ligne_excel']}):")
                for champ, diff in site_data['differences'].items():
                    print(f"      {diff['colonne_excel']} → {champ}:")
                    print(f"         Excel: {diff['valeur_excel']}")
                    print(f"         Base:  {diff['valeur_db']}")
                count += 1

        # Erreurs par type
        if self.rapport['erreurs_par_type']:
            print(f"\n📈 ERREURS PAR TYPE:")
            for type_erreur, nombre in self.rapport['erreurs_par_type'].items():
                print(f"   {type_erreur}: {nombre} erreurs")

        # Recommandations
        if self.rapport['recommandations']:
            print(f"\n💡 RECOMMANDATIONS DE CORRECTION:")
            for i, rec in enumerate(self.rapport['recommandations'], 1):
                print(f"\n   {i}. {rec['type']}:")
                print(f"      Problème: {rec['probleme']}")
                print(f"      Solution: {rec['solution']}")
                if rec.get('code_suggestion'):
                    print(f"      Code suggéré:{rec['code_suggestion']}")

    def sauvegarder_rapport_json(self, fichier_sortie="rapport_integrite_import.json"):
        """
        Sauvegarde le rapport en JSON pour analyse ultérieure
        """
        try:
            # Convertir les objets non sérialisables
            rapport_json = json.dumps(self.rapport, indent=2, default=str, ensure_ascii=False)

            with open(fichier_sortie, 'w', encoding='utf-8') as f:
                f.write(rapport_json)

            print(f"\n💾 Rapport sauvegardé: {fichier_sortie}")
            return True
        except Exception as e:
            print(f"\n❌ Erreur sauvegarde: {e}")
            return False

    def executer_validation(self):
        """
        Exécute la validation complète
        """
        print("🚀 DÉMARRAGE DE LA VALIDATION D'INTÉGRITÉ D'IMPORT")
        print("="*60)

        # Étape 1: Charger les données
        if not self.charger_donnees():
            return False

        # Étape 2: Analyser les correspondances
        self.analyser_correspondances()

        # Étape 3: Calculer les statistiques
        self.calculer_statistiques()

        # Étape 4: Générer les recommandations
        self.generer_recommandations()

        # Étape 5: Afficher le rapport
        self.afficher_rapport()

        # Étape 6: Sauvegarder le rapport
        self.sauvegarder_rapport_json()

        return True


def main():
    """
    Fonction principale
    """
    # Chemin vers le fichier Excel
    excel_file = "import2-26Sept-2025 Clean.xlsx"

    if not os.path.exists(excel_file):
        print(f"❌ Fichier Excel non trouvé: {excel_file}")
        print("   Veuillez placer le fichier dans le répertoire courant")
        return

    # Créer et exécuter le validateur
    validator = ImportIntegrityValidator(excel_file)
    success = validator.executer_validation()

    if success:
        print("\n✅ Validation terminée avec succès")
    else:
        print("\n❌ Validation échouée")


if __name__ == "__main__":
    main()

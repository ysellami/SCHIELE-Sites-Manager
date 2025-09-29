"""
Service d'import simplifié sans pandas (fallback)
"""
import openpyxl
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.conf import settings
import logging
import re
from datetime import datetime, date
from decimal import Decimal, InvalidOperation

from sites.models import Site
from .models import ImportExportSession

logger = logging.getLogger(__name__)


class SimpleImportService:
    """
    Service d'import simplifié utilisant openpyxl directement
    """
    
    def __init__(self, session):
        self.session = session
        self.erreurs = []
        self.avertissements = []
        
    def analyser_fichier(self):
        """
        Analyse le fichier Excel avec openpyxl
        """
        try:
            self.session.statut = SiteImportSession.StatutSession.ANALYSE
            self.session.save()
            
            # Ouvrir le fichier Excel
            workbook = openpyxl.load_workbook(self.session.fichier_excel.path)
            
            # Sélectionner la feuille
            if self.session.nom_feuille in workbook.sheetnames:
                worksheet = workbook[self.session.nom_feuille]
            else:
                # Prendre la première feuille
                worksheet = workbook.active
            
            # Lire les données
            data = []
            headers = []
            
            for row_num, row in enumerate(worksheet.iter_rows(values_only=True), 1):
                if row_num == 1:
                    # En-têtes
                    headers = [str(cell) if cell is not None else f"Colonne_{i}" for i, cell in enumerate(row)]
                else:
                    # Données
                    if any(cell is not None for cell in row):  # Ignorer les lignes vides
                        row_data = {}
                        for i, cell in enumerate(row):
                            if i < len(headers):
                                row_data[headers[i]] = cell
                        data.append(row_data)
            
            # Analyser la structure
            analyse = {
                'nb_lignes': len(data),
                'nb_colonnes': len(headers),
                'colonnes': headers,
                'echantillon_donnees': {}
            }
            
            # Échantillon de données
            for header in headers:
                valeurs = [str(row.get(header, '')) for row in data[:3] if row.get(header) is not None]
                analyse['echantillon_donnees'][header] = valeurs
            
            # Sauvegarder l'analyse
            self.session.nb_lignes_total = len(data)
            self.session.nb_lignes_analysees = len(data)
            self.session.rapport_analyse = analyse
            self.session.progression = 25
            self.session.save()
            
            return data, analyse
            
        except Exception as e:
            logger.error(f"Erreur lors de l'analyse du fichier: {e}")
            self.session.statut = SiteImportSession.StatutSession.ERREUR
            self.session.save()
            raise
    
    def valider_donnees(self, data):
        """
        Valide les données extraites
        """
        try:
            self.session.statut = SiteImportSession.StatutSession.VALIDATION
            self.session.save()
            
            erreurs = []
            avertissements = []
            lignes_valides = 0
            
            for i, row in enumerate(data, 2):  # Ligne 2 = première ligne de données
                erreurs_ligne = []
                
                # Validation des champs obligatoires
                libelle = str(row.get('Libellé', '')).strip()
                region = str(row.get('Région', '')).strip()
                province = str(row.get('Province', '')).strip()
                
                if not libelle:
                    erreurs_ligne.append("Libellé manquant")
                if not region:
                    erreurs_ligne.append("Région manquante")
                if not province:
                    erreurs_ligne.append("Province manquante")
                
                # Validation de la capacité
                capacite = row.get('Capacité_en_l/s', '')
                if capacite:
                    try:
                        capacite_val = float(capacite)
                        if capacite_val <= 0:
                            erreurs_ligne.append("Capacité doit être positive")
                    except (ValueError, TypeError):
                        erreurs_ligne.append("Capacité invalide")
                
                # Validation du type de traitement
                type_traitement = str(row.get('Type_de_traitement', '')).strip().lower()
                if type_traitement and type_traitement not in ['dessalement', 'déminéralisation', 'demineralisation']:
                    erreurs_ligne.append("Type de traitement invalide (Dessalement ou Déminéralisation)")
                
                if erreurs_ligne:
                    erreurs.append({
                        'ligne': i,
                        'erreurs': erreurs_ligne
                    })
                else:
                    lignes_valides += 1
            
            # Rapport de validation
            rapport = {
                'nb_lignes_total': len(data),
                'nb_lignes_valides': lignes_valides,
                'nb_erreurs': len(erreurs),
                'nb_avertissements': len(avertissements),
                'erreurs': erreurs,
                'avertissements': avertissements
            }
            
            # Sauvegarder le rapport
            self.session.nb_erreurs = len(erreurs)
            self.session.rapport_validation = rapport
            self.session.progression = 50
            self.session.save()
            
            return rapport
            
        except Exception as e:
            logger.error(f"Erreur lors de la validation: {e}")
            self.session.statut = SiteImportSession.StatutSession.ERREUR
            self.session.save()
            raise
    
    def importer_sites(self, data):
        """
        Importe les sites validés
        """
        try:
            self.session.statut = SiteImportSession.StatutSession.IMPORT
            self.session.date_debut = timezone.now()
            self.session.save()
            
            sites_crees = 0
            sites_mis_a_jour = 0
            erreurs_import = []
            
            with transaction.atomic():
                for i, row in enumerate(data, 2):
                    try:
                        # Ignorer les lignes avec erreurs
                        if self._ligne_a_erreurs(i):
                            continue
                        
                        # Convertir les données
                        site_data = self._convertir_ligne_vers_site(row)
                        
                        # Créer ou mettre à jour
                        if self.session.mettre_a_jour_existants:
                            site, created = Site.objects.get_or_create(
                                libelle=site_data['libelle'],
                                region=site_data['region'],
                                province=site_data['province'],
                                defaults=site_data
                            )
                            if created:
                                sites_crees += 1
                            else:
                                # Mettre à jour
                                for key, value in site_data.items():
                                    if key not in ['libelle', 'region', 'province']:
                                        setattr(site, key, value)
                                site.save()
                                sites_mis_a_jour += 1
                        else:
                            site = Site.objects.create(**site_data)
                            sites_crees += 1
                        
                    except Exception as e:
                        erreurs_import.append({
                            'ligne': i,
                            'erreur': str(e)
                        })
            
            # Finaliser
            self.session.nb_lignes_importees = sites_crees + sites_mis_a_jour
            self.session.statut = SiteImportSession.StatutSession.TERMINE
            self.session.date_fin = timezone.now()
            self.session.progression = 100
            
            rapport = {
                'sites_crees': sites_crees,
                'sites_mis_a_jour': sites_mis_a_jour,
                'erreurs_import': erreurs_import,
                'message': f"Import terminé: {sites_crees} sites créés, {sites_mis_a_jour} mis à jour"
            }
            
            self.session.rapport_import = rapport
            self.session.save()
            
            return rapport
            
        except Exception as e:
            logger.error(f"Erreur lors de l'import: {e}")
            self.session.statut = SiteImportSession.StatutSession.ERREUR
            self.session.date_fin = timezone.now()
            self.session.save()
            raise
    
    def _ligne_a_erreurs(self, ligne_num):
        """Vérifie si une ligne a des erreurs de validation"""
        if hasattr(self.session, 'rapport_validation') and self.session.rapport_validation:
            erreurs = self.session.rapport_validation.get('erreurs', [])
            return any(err['ligne'] == ligne_num for err in erreurs)
        return False
    
    def _convertir_ligne_vers_site(self, row):
        """Convertit une ligne Excel en données de site"""
        site_data = {
            'libelle': str(row.get('Libellé', '')).strip(),
            'region': str(row.get('Région', '')).strip(),
            'province': str(row.get('Province', '')).strip(),
            'statut': 'non_lance',
            'avancement': 0,
        }
        
        # Type de traitement
        type_traitement = str(row.get('Type_de_traitement', '')).strip().lower()
        if type_traitement in ['dessalement']:
            site_data['type_de_traitement'] = 'dessalement'
        elif type_traitement in ['déminéralisation', 'demineralisation']:
            site_data['type_de_traitement'] = 'demineralisation'
        else:
            site_data['type_de_traitement'] = 'dessalement'  # Par défaut
        
        # Capacité
        capacite = row.get('Capacité_en_l/s', '')
        if capacite:
            try:
                site_data['capacite_en_lps'] = float(capacite)
            except (ValueError, TypeError):
                site_data['capacite_en_lps'] = 0
        
        # Champs optionnels
        site_data['chef_de_projet'] = str(row.get('Chef_de_Projet', '')).strip()
        site_data['responsable_travaux'] = str(row.get('Responsable_Travaux', '')).strip()
        site_data['commentaires'] = str(row.get('Commentaires', '')).strip()
        
        # Générer un code station
        site_data['code_station'] = self._generer_code_station(site_data)
        
        return site_data
    
    def _generer_code_station(self, site_data):
        """Génère un code station unique"""
        region_code = site_data['region'][:2].upper()
        province_code = site_data['province'][:3].upper()
        type_code = 'DES' if site_data['type_de_traitement'] == 'dessalement' else 'DEM'
        
        # Trouver le prochain numéro
        base_code = f"{region_code}-{province_code}-{type_code}"
        existing_codes = Site.objects.filter(code_station__startswith=base_code).count()
        
        return f"{base_code}-{existing_codes + 1:03d}"

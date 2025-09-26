"""
Services pour l'import/export des données
"""
import pandas as pd
import numpy as np
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.conf import settings
from django.core.files.base import ContentFile
import logging
import re
from datetime import datetime, date
from decimal import Decimal, InvalidOperation
import json
import io

from sites.models import Site
from .models import SiteImportSession, SiteImportMapping

logger = logging.getLogger(__name__)


class SiteImportService:
    """
    Service pour l'import des sites depuis Excel
    """
    
    # Mapping par défaut des colonnes Excel vers les champs Site
    DEFAULT_MAPPING = {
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
    
    # Transformation des types de traitement
    TYPE_TRAITEMENT_MAPPING = {
        'Déminéralisation': 'demineralisation',
        'Dessalement': 'dessalement',
        'Demineralisation': 'demineralisation',
        'Dessalement': 'dessalement',
    }
    
    def __init__(self, session: SiteImportSession):
        self.session = session
        self.erreurs = []
        self.avertissements = []
        self.sites_crees = []
        self.sites_mis_a_jour = []
        
    def analyser_fichier(self):
        """
        Analyse le fichier Excel et extrait les informations de base
        """
        try:
            self.session.statut = SiteImportSession.StatutSession.ANALYSE
            self.session.save()
            
            # Lire le fichier Excel
            df = pd.read_excel(
                self.session.fichier_excel.path,
                sheet_name=self.session.nom_feuille
            )
            
            # Nettoyer les données
            df = self._nettoyer_dataframe(df)
            
            # Analyser la structure
            analyse = {
                'nb_lignes': len(df),
                'nb_colonnes': len(df.columns),
                'colonnes': list(df.columns),
                'types_colonnes': {col: str(df[col].dtype) for col in df.columns},
                'valeurs_nulles': {col: int(df[col].isnull().sum()) for col in df.columns},
                'echantillon_donnees': {}
            }
            
            # Échantillon de données pour chaque colonne
            for col in df.columns:
                valeurs_non_nulles = df[col].dropna().head(3).tolist()
                analyse['echantillon_donnees'][col] = [str(v) for v in valeurs_non_nulles]
            
            # Identifier les colonnes mappables
            colonnes_mappees = self._identifier_mapping_colonnes(df.columns)
            analyse['mapping_suggere'] = colonnes_mappees
            
            # Sauvegarder l'analyse
            self.session.nb_lignes_total = len(df)
            self.session.nb_lignes_analysees = len(df)
            self.session.rapport_analyse = analyse
            self.session.progression = 25
            self.session.save()
            
            return df, analyse
            
        except Exception as e:
            logger.error(f"Erreur lors de l'analyse du fichier: {e}")
            self.session.statut = SiteImportSession.StatutSession.ERREUR
            self.session.save()
            raise
    
    def valider_donnees(self, df):
        """
        Valide les données avant import
        """
        try:
            self.session.statut = SiteImportSession.StatutSession.VALIDATION
            self.session.progression = 50
            self.session.save()
            
            erreurs_validation = []
            avertissements_validation = []
            lignes_valides = 0
            
            for index, row in df.iterrows():
                erreurs_ligne = []
                avertissements_ligne = []
                
                # Validation des champs obligatoires - AMÉLIORATION
                libelle = row.get('Libellé', '')
                if pd.isna(libelle) or not str(libelle).strip():
                    erreurs_ligne.append("Libellé manquant ou vide")
                elif len(str(libelle).strip()) > 255:
                    erreurs_ligne.append(f"Libellé trop long (max 255 caractères): {len(str(libelle).strip())}")

                region = row.get('Région', '')
                if pd.isna(region) or not str(region).strip():
                    erreurs_ligne.append("Région manquante ou vide")
                elif len(str(region).strip()) > 100:
                    erreurs_ligne.append(f"Région trop longue (max 100 caractères): {len(str(region).strip())}")

                province = row.get('Province', '')
                if pd.isna(province) or not str(province).strip():
                    erreurs_ligne.append("Province manquante ou vide")
                elif len(str(province).strip()) > 100:
                    erreurs_ligne.append(f"Province trop longue (max 100 caractères): {len(str(province).strip())}")

                # Validation du type de traitement - AMÉLIORATION
                type_traitement = row.get('Type_de_traitement', '')
                if not pd.isna(type_traitement) and str(type_traitement).strip():
                    type_clean = str(type_traitement).strip().lower()
                    if type_clean not in ['dessalement', 'demineralisation', 'déminéralisation']:
                        erreurs_ligne.append(f"Type de traitement invalide: '{type_traitement}'. Valeurs acceptées: Dessalement, Déminéralisation")
                else:
                    avertissements_ligne.append("Type de traitement non spécifié, 'Dessalement' sera utilisé par défaut")
                
                # Validation de la capacité - AMÉLIORATION
                capacite = row.get('Capacité_en_l/s', '')
                if not pd.isna(capacite) and str(capacite).strip():
                    try:
                        capacite_val = float(capacite)
                        if capacite_val <= 0:
                            erreurs_ligne.append("La capacité doit être positive (> 0)")
                        elif capacite_val > 10000:  # Limite raisonnable
                            avertissements_ligne.append(f"Capacité très élevée: {capacite_val} L/s")
                    except (ValueError, TypeError):
                        erreurs_ligne.append(f"Capacité invalide (doit être un nombre): {capacite}")
                else:
                    avertissements_ligne.append("Capacité non spécifiée, valeur par défaut utilisée")
                
                # Validation des dates
                self._valider_dates_ligne(row, erreurs_ligne, avertissements_ligne)
                
                # Vérification des doublons
                if self.session.ignorer_doublons:
                    doublon = self._verifier_doublon(row)
                    if doublon:
                        if self.session.mettre_a_jour_existants:
                            avertissements_ligne.append(f"Site existant sera mis à jour: {doublon}")
                        else:
                            avertissements_ligne.append(f"Site doublon ignoré: {doublon}")
                
                # Enregistrer les erreurs/avertissements de la ligne
                if erreurs_ligne:
                    erreurs_validation.append({
                        'ligne': index + 2,  # +2 car index commence à 0 et ligne 1 = headers
                        'erreurs': erreurs_ligne,
                        'donnees': row.to_dict()
                    })
                else:
                    lignes_valides += 1
                
                if avertissements_ligne:
                    avertissements_validation.append({
                        'ligne': index + 2,
                        'avertissements': avertissements_ligne,
                        'donnees': row.to_dict()
                    })
            
            # Sauvegarder le rapport de validation
            rapport_validation = {
                'nb_lignes_validees': len(df),
                'nb_lignes_valides': lignes_valides,
                'nb_erreurs': len(erreurs_validation),
                'nb_avertissements': len(avertissements_validation),
                'erreurs': self._nettoyer_pour_json(erreurs_validation),
                'avertissements': self._nettoyer_pour_json(avertissements_validation)
            }
            
            self.session.nb_lignes_valides = lignes_valides
            self.session.nb_erreurs = len(erreurs_validation)
            self.session.nb_avertissements = len(avertissements_validation)
            self.session.rapport_validation = rapport_validation
            self.session.progression = 75
            self.session.save()
            
            return rapport_validation
            
        except Exception as e:
            logger.error(f"Erreur lors de la validation: {e}")
            self.session.statut = SiteImportSession.StatutSession.ERREUR
            self.session.save()
            raise
    
    def importer_sites(self, df):
        """
        Importe les sites validés
        """
        try:
            self.session.statut = SiteImportSession.StatutSession.IMPORT
            self.session.date_debut = timezone.now()
            self.session.save()
            
            sites_importes = 0
            erreurs_import = []
            
            with transaction.atomic():
                for index, row in df.iterrows():
                    try:
                        # Ignorer les lignes avec erreurs de validation
                        if self._ligne_a_des_erreurs(index + 2):
                            continue
                        
                        # Créer ou mettre à jour le site
                        site_data = self._convertir_ligne_vers_site(row)
                        
                        if self.session.mettre_a_jour_existants:
                            site, created = self._creer_ou_mettre_a_jour_site(site_data)
                            if created:
                                self.sites_crees.append(site)
                            else:
                                self.sites_mis_a_jour.append(site)
                        else:
                            site = self._creer_site(site_data)
                            self.sites_crees.append(site)
                        
                        sites_importes += 1
                        
                    except Exception as e:
                        erreurs_import.append({
                            'ligne': index + 2,
                            'erreur': str(e),
                            'donnees': row.to_dict()
                        })
                        logger.error(f"Erreur import ligne {index + 2}: {e}")
            
            # Finaliser l'import
            self.session.nb_lignes_importees = sites_importes
            self.session.date_fin = timezone.now()
            self.session.progression = 100
            
            if erreurs_import:
                self.session.statut = SiteImportSession.StatutSession.ERREUR
                rapport_import = {
                    'sites_importes': sites_importes,
                    'sites_crees': len(self.sites_crees),
                    'sites_mis_a_jour': len(self.sites_mis_a_jour),
                    'erreurs_import': erreurs_import
                }
            else:
                self.session.statut = SiteImportSession.StatutSession.TERMINE
                rapport_import = {
                    'sites_importes': sites_importes,
                    'sites_crees': len(self.sites_crees),
                    'sites_mis_a_jour': len(self.sites_mis_a_jour),
                    'message': f"Import terminé avec succès: {sites_importes} sites importés"
                }
            
            self.session.rapport_import = rapport_import
            self.session.save()
            
            # Générer le rapport final
            self._generer_rapport_final()
            
            return rapport_import
            
        except Exception as e:
            logger.error(f"Erreur lors de l'import: {e}")
            self.session.statut = SiteImportSession.StatutSession.ERREUR
            self.session.date_fin = timezone.now()
            self.session.save()
            raise

    def _nettoyer_dataframe(self, df):
        """
        Nettoie le DataFrame des données Excel
        """
        # Supprimer les lignes complètement vides
        df = df.dropna(how='all')

        # Nettoyer les noms de colonnes
        df.columns = df.columns.str.strip()

        # Remplacer les valeurs NaN par des chaînes vides pour les colonnes texte
        colonnes_texte = ['Région', 'Province', 'Libellé', 'Type_de_traitement', 'Commentaires']
        for col in colonnes_texte:
            if col in df.columns:
                df[col] = df[col].fillna('')

        return df

    def _identifier_mapping_colonnes(self, colonnes_excel):
        """
        Identifie le mapping entre colonnes Excel et champs Site
        """
        mapping = {}

        for col_excel in colonnes_excel:
            # Recherche exacte
            if col_excel in self.DEFAULT_MAPPING:
                mapping[col_excel] = self.DEFAULT_MAPPING[col_excel]
            else:
                # Recherche approximative
                for pattern, champ in self.DEFAULT_MAPPING.items():
                    if pattern.lower() in col_excel.lower() or col_excel.lower() in pattern.lower():
                        mapping[col_excel] = champ
                        break

        return mapping

    def _valider_dates_ligne(self, row, erreurs, avertissements):
        """
        Valide les dates d'une ligne - AMÉLIORATION
        """
        colonnes_dates = ['Date_d\'OS', 'Date_de_Fin_Contractuelle']
        from datetime import date

        dates_converties = {}

        for col in colonnes_dates:
            valeur = row.get(col)
            if not pd.isna(valeur) and str(valeur).strip():
                try:
                    date_convertie = self._convertir_date(valeur)
                    if date_convertie:
                        dates_converties[col] = date_convertie

                        # Validation de cohérence des dates
                        if date_convertie > date.today():
                            if col == 'Date_d\'OS':
                                avertissements.append(f"Date d'OS dans le futur: {date_convertie}")
                        elif date_convertie.year < 2020:
                            avertissements.append(f"Date très ancienne pour {col}: {date_convertie}")
                    else:
                        erreurs.append(f"Format de date invalide pour {col}: {valeur}. Formats acceptés: YYYY-MM-DD, DD/MM/YYYY, DD-MM-YYYY")

                except Exception as e:
                    erreurs.append(f"Erreur validation date {col}: {e}")

        # Validation de cohérence entre les dates
        if 'Date_d\'OS' in dates_converties and 'Date_de_Fin_Contractuelle' in dates_converties:
            date_os = dates_converties['Date_d\'OS']
            date_fin = dates_converties['Date_de_Fin_Contractuelle']

            if date_fin <= date_os:
                erreurs.append(f"La date de fin contractuelle ({date_fin}) doit être postérieure à la date d'OS ({date_os})")
            elif (date_fin - date_os).days > 1095:  # Plus de 3 ans
                avertissements.append(f"Durée de projet très longue: {(date_fin - date_os).days} jours")

    def _verifier_doublon(self, row):
        """
        Vérifie si un site existe déjà
        """
        libelle = row.get('Libellé', '').strip()
        region = row.get('Région', '').strip()
        province = row.get('Province', '').strip()

        if libelle and region and province:
            try:
                site_existant = Site.objects.filter(
                    libelle__iexact=libelle,
                    region__iexact=region,
                    province__iexact=province
                ).first()

                if site_existant:
                    return f"{site_existant.code_site} - {site_existant.libelle}"
            except Exception:
                pass

        return None

    def _ligne_a_des_erreurs(self, numero_ligne):
        """
        Vérifie si une ligne a des erreurs de validation
        """
        if 'erreurs' in self.session.rapport_validation:
            for erreur in self.session.rapport_validation['erreurs']:
                if erreur['ligne'] == numero_ligne:
                    return True
        return False

    def _convertir_ligne_vers_site(self, row):
        """
        Convertit une ligne Excel vers les données Site
        """
        site_data = {}

        # Champs de base
        site_data['libelle'] = str(row.get('Libellé', '')).strip()
        site_data['region'] = str(row.get('Région', '')).strip()
        site_data['province'] = str(row.get('Province', '')).strip()

        # Type de traitement - CORRECTION: utiliser le bon nom de champ
        type_traitement = str(row.get('Type_de_traitement', '')).strip().lower()
        if type_traitement in ['dessalement', 'demineralisation', 'déminéralisation']:
            if type_traitement in ['demineralisation', 'déminéralisation']:
                site_data['type_de_traitement'] = 'demineralisation'
            else:
                site_data['type_de_traitement'] = 'dessalement'
        else:
            site_data['type_de_traitement'] = 'dessalement'  # Valeur par défaut

        # Capacité - CORRECTION: utiliser le bon nom de champ
        capacite = row.get('Capacité_en_l/s')
        if not pd.isna(capacite):
            try:
                site_data['capacite_en_lps'] = float(capacite)
            except (ValueError, TypeError):
                site_data['capacite_en_lps'] = 1.0  # Valeur par défaut
        else:
            site_data['capacite_en_lps'] = 1.0  # Valeur par défaut

        # Dates - CORRECTION: utiliser les bons noms de champs du modèle
        date_os = row.get('Date_d\'OS')
        if not pd.isna(date_os):
            converted_date = self._convertir_date(date_os)
            if converted_date:
                site_data['date_dos'] = converted_date  # Correspond au champ du modèle

        date_fin = row.get('Date_de_Fin_Contractuelle')
        if not pd.isna(date_fin):
            converted_date = self._convertir_date(date_fin)
            if converted_date:
                site_data['date_de_fin_contractuelle'] = converted_date  # Correspond au champ du modèle

        # Dates par défaut si non fournies - utiliser les bons noms de champs
        if 'date_dos' not in site_data:
            from datetime import date
            site_data['date_dos'] = date.today()

        if 'date_de_fin_contractuelle' not in site_data:
            from datetime import date, timedelta
            site_data['date_de_fin_contractuelle'] = date.today() + timedelta(days=365)

        # Responsables - CORRECTION: utiliser les bons noms de champs (CharField dans le modèle)
        chef_projet = row.get('Chef_de_Projet')
        if not pd.isna(chef_projet) and str(chef_projet).strip():
            site_data['chef_de_projet'] = str(chef_projet).strip()

        responsable = row.get('Responsable_Travaux')
        if not pd.isna(responsable) and str(responsable).strip():
            site_data['responsable_travaux'] = str(responsable).strip()

        # Commentaires
        commentaires = row.get('Commentaires')
        if not pd.isna(commentaires) and str(commentaires).strip():
            site_data['commentaires'] = str(commentaires).strip()

        # Entreprises (si présentes dans le fichier Excel)
        maitre_oeuvre = row.get('Maître_d\'œuvre')
        if not pd.isna(maitre_oeuvre) and str(maitre_oeuvre).strip():
            site_data['maitre_oeuvre'] = str(maitre_oeuvre).strip()

        entreprise = row.get('Entreprise_principale')
        if not pd.isna(entreprise) and str(entreprise).strip():
            site_data['entreprise_principale'] = str(entreprise).strip()

        # Générer un code station unique - CORRECTION: utiliser le bon nom de champ
        site_data['code_station'] = self._generer_code_station(site_data)

        # Valeurs par défaut - utiliser les bons noms de champs du modèle
        site_data['statut'] = 'non_lance'
        site_data['avancement'] = 0
        site_data['budget_previsionnel'] = 0
        site_data['montant_facture'] = 0
        site_data['montant_paye'] = 0

        return site_data

    def _convertir_date(self, valeur_date):
        """
        Convertit une valeur en date avec support prioritaire du format français DD/MM/YYYY
        """
        if pd.isna(valeur_date):
            return None

        # Si c'est déjà un objet datetime/timestamp
        if isinstance(valeur_date, (datetime, pd.Timestamp)):
            return valeur_date.date()

        # Si c'est un objet date
        if isinstance(valeur_date, date):
            return valeur_date

        # Si c'est une chaîne de caractères
        if isinstance(valeur_date, str):
            valeur_date = valeur_date.strip()
            if not valeur_date:
                return None

            # Formats supportés - PRIORITÉ AU FORMAT FRANÇAIS
            formats = [
                '%d/%m/%Y',    # Format français DD/MM/YYYY (priorité)
                '%d-%m-%Y',    # Format français DD-MM-YYYY
                '%d.%m.%Y',    # Format français DD.MM.YYYY
                '%Y-%m-%d',    # Format ISO YYYY-MM-DD
                '%d/%m/%y',    # Format français court DD/MM/YY
                '%d-%m-%y',    # Format français court DD-MM-YY
            ]

            for fmt in formats:
                try:
                    parsed_date = datetime.strptime(valeur_date, fmt).date()

                    # Validation de cohérence pour les années courtes
                    if fmt in ['%d/%m/%y', '%d-%m-%y']:
                        # Si l'année est < 50, on considère 20xx, sinon 19xx
                        if parsed_date.year < 1950:
                            parsed_date = parsed_date.replace(year=parsed_date.year + 100)

                    return parsed_date

                except ValueError:
                    continue

        # Si c'est un nombre (timestamp Excel)
        if isinstance(valeur_date, (int, float)):
            try:
                # Excel stocke les dates comme nombre de jours depuis 1900-01-01
                if valeur_date > 25569:  # 1970-01-01 en format Excel
                    excel_date = pd.to_datetime(valeur_date, origin='1899-12-30', unit='D')
                    return excel_date.date()
            except:
                pass

        return None

    def _generer_code_station(self, site_data):
        """
        Génère un code station unique - CORRECTION: renommé et utilise le bon champ
        """
        region_code = site_data.get('region', '')[:2].upper()
        province_code = site_data.get('province', '')[:3].upper()
        type_code = 'DEM' if site_data.get('type_de_traitement') == 'demineralisation' else 'DES'

        # Trouver le prochain numéro disponible
        base_code = f"{region_code}-{province_code}-{type_code}"
        numero = 1

        while True:
            code_complet = f"{base_code}-{numero:03d}"
            if not Site.objects.filter(code_station=code_complet).exists():  # CORRECTION: code_station
                return code_complet
            numero += 1

            # Sécurité pour éviter une boucle infinie
            if numero > 999:
                import uuid
                return f"{base_code}-{str(uuid.uuid4())[:8].upper()}"

    def _creer_ou_mettre_a_jour_site(self, site_data):
        """
        Crée ou met à jour un site
        """
        try:
            site, created = Site.objects.get_or_create(
                libelle=site_data['libelle'],
                region=site_data['region'],
                province=site_data['province'],
                defaults=site_data
            )

            if not created and self.session.mettre_a_jour_existants:
                # Mettre à jour les champs
                for champ, valeur in site_data.items():
                    if champ not in ['libelle', 'region', 'province']:
                        setattr(site, champ, valeur)
                site.save()

            return site, created

        except Exception as e:
            logger.error(f"Erreur création/mise à jour site: {e}")
            raise

    def _creer_site(self, site_data):
        """
        Crée un nouveau site
        """
        try:
            # Créer le site directement (plus besoin de séparer les champs temporaires)
            site = Site.objects.create(**site_data)
            return site
        except Exception as e:
            logger.error(f"Erreur création site: {e}")
            raise

    def _generer_rapport_final(self):
        """
        Génère le rapport final d'import
        """
        try:
            rapport = {
                'session': {
                    'nom': self.session.nom,
                    'date_debut': self.session.date_debut.isoformat() if self.session.date_debut else None,
                    'date_fin': self.session.date_fin.isoformat() if self.session.date_fin else None,
                    'duree': str(self.session.duree_execution) if self.session.duree_execution else None,
                    'utilisateur': self.session.utilisateur.get_full_name() or self.session.utilisateur.email
                },
                'statistiques': {
                    'lignes_total': self.session.nb_lignes_total,
                    'lignes_analysees': self.session.nb_lignes_analysees,
                    'lignes_valides': self.session.nb_lignes_valides,
                    'lignes_importees': self.session.nb_lignes_importees,
                    'erreurs': self.session.nb_erreurs,
                    'avertissements': self.session.nb_avertissements,
                    'taux_reussite': self.session.taux_reussite
                },
                'resultats': {
                    'sites_crees': len(self.sites_crees),
                    'sites_mis_a_jour': len(self.sites_mis_a_jour),
                    'codes_sites_crees': [site.code_site for site in self.sites_crees],
                    'codes_sites_mis_a_jour': [site.code_site for site in self.sites_mis_a_jour]
                }
            }

            # Sauvegarder le rapport en JSON
            rapport_json = json.dumps(rapport, indent=2, ensure_ascii=False)
            fichier_rapport = ContentFile(rapport_json.encode('utf-8'))

            nom_fichier = f"rapport_import_{self.session.id}_{timezone.now().strftime('%Y%m%d_%H%M%S')}.json"
            self.session.fichier_rapport.save(nom_fichier, fichier_rapport)

        except Exception as e:
            logger.error(f"Erreur génération rapport final: {e}")

    def _nettoyer_pour_json(self, data):
        """
        Nettoie les données pour la sérialisation JSON
        """
        if isinstance(data, list):
            return [self._nettoyer_pour_json(item) for item in data]
        elif isinstance(data, dict):
            return {key: self._nettoyer_pour_json(value) for key, value in data.items()}
        elif pd.isna(data):
            return None
        elif hasattr(data, 'isoformat'):  # datetime objects
            return data.isoformat()
        else:
            return data


class SiteExportService:
    """
    Service pour l'export des sites vers Excel avec format de dates français
    """

    def __init__(self, format_export='excel'):
        self.format_export = format_export
        self.erreurs = []

    def _formater_date_francaise(self, date_obj):
        """
        Formate une date au format français DD/MM/YYYY
        """
        if date_obj is None:
            return ''

        if isinstance(date_obj, str):
            return date_obj

        try:
            return date_obj.strftime('%d/%m/%Y')
        except (AttributeError, ValueError):
            return str(date_obj) if date_obj else ''

    def exporter_sites(self, sites_queryset, nom_fichier=None):
        """
        Exporte les sites vers Excel
        """
        try:
            if not nom_fichier:
                nom_fichier = f"export_sites_{timezone.now().strftime('%Y%m%d_%H%M%S')}.xlsx"

            # Préparer les données
            donnees = []
            for site in sites_queryset:
                donnees.append({
                    'Code Site': site.code_site,
                    'Libellé': site.libelle,
                    'Région': site.region,
                    'Province': site.province,
                    'Commune': site.commune or '',
                    'Type de traitement': site.get_type_traitement_display(),
                    'Capacité (l/s)': site.capacite_lps,
                    'Statut': site.get_statut_display(),
                    'Avancement (%)': site.avancement,
                    'Budget prévisionnel': site.budget_previsionnel,
                    'Montant facturé': site.montant_facture,
                    'Montant payé': site.montant_paye,
                    'Date début contractuelle': self._formater_date_francaise(site.date_debut_contractuelle),
                    'Date fin contractuelle': self._formater_date_francaise(site.date_fin_contractuelle),
                    'Date d\'OS': self._formater_date_francaise(site.date_dos),
                    'Date dernier forage': self._formater_date_francaise(site.date_dernier_forage),
                    'Maître d\'œuvre': site.maitre_oeuvre or '',
                    'Entreprise principale': site.entreprise_principale or '',
                    'Responsable site': site.responsable_site.get_full_name() if site.responsable_site else '',
                    'Chef de projet': site.chef_projet.get_full_name() if site.chef_projet else '',
                    'Latitude': site.latitude,
                    'Longitude': site.longitude,
                    'Date création': site.created_at.strftime('%d/%m/%Y %H:%M'),
                    'Date modification': site.updated_at.strftime('%d/%m/%Y %H:%M'),
                })

            # Créer le DataFrame
            df = pd.DataFrame(donnees)

            # Créer le fichier Excel en mémoire
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='Sites', index=False)

                # Formater la feuille
                worksheet = writer.sheets['Sites']

                # Ajuster la largeur des colonnes
                for column in worksheet.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 50)
                    worksheet.column_dimensions[column_letter].width = adjusted_width

            output.seek(0)
            return output, nom_fichier

        except Exception as e:
            logger.error(f"Erreur lors de l'export: {e}")
            self.erreurs.append(str(e))
            raise

    def exporter_sites_excel(self, sites_queryset, options=None):
        """
        Exporte les sites vers Excel avec options
        """
        return self.exporter_sites(sites_queryset)

    def exporter_sites_csv(self, sites_queryset, options=None):
        """
        Exporte les sites vers CSV
        """
        import pandas as pd
        from django.http import HttpResponse
        from datetime import datetime

        # Préparer les données
        data = []
        for site in sites_queryset:
            data.append({
                'Code Site': site.code_site,
                'Libellé': site.libelle,
                'Région': site.region,
                'Province': site.province,
                'Type de traitement': site.get_type_traitement_display(),
                'Capacité (L/s)': float(site.capacite_lps),
                'Statut': site.get_statut_display(),
                'Avancement (%)': site.avancement,
                'Date début contractuelle': self._formater_date_francaise(site.date_debut_contractuelle),
                'Date fin contractuelle': self._formater_date_francaise(site.date_fin_contractuelle),
                'Date d\'OS': self._formater_date_francaise(site.date_dos),
                'Date dernier forage': self._formater_date_francaise(site.date_dernier_forage),
            })

        # Créer le DataFrame
        df = pd.DataFrame(data)

        # Créer la réponse CSV
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        filename = f"export_sites_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'

        # Écrire le CSV avec BOM pour Excel
        response.write('\ufeff')  # BOM UTF-8
        df.to_csv(response, index=False, encoding='utf-8')

        return response

    def exporter_sites_json(self, sites_queryset, options=None):
        """
        Exporte les sites vers JSON
        """
        from django.http import HttpResponse
        from datetime import datetime
        import json

        # Préparer les données
        data = []
        for site in sites_queryset:
            data.append({
                'code_site': site.code_site,
                'libelle': site.libelle,
                'region': site.region,
                'province': site.province,
                'type_traitement': site.type_traitement,
                'capacite_lps': float(site.capacite_lps),
                'statut': site.statut,
                'avancement': site.avancement,
                'date_debut_contractuelle': site.date_debut_contractuelle.isoformat() if site.date_debut_contractuelle else None,
                'date_fin_contractuelle': site.date_fin_contractuelle.isoformat() if site.date_fin_contractuelle else None,
            })

        # Créer la réponse JSON
        response = HttpResponse(content_type='application/json; charset=utf-8')
        filename = f"export_sites_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'

        json.dump(data, response, ensure_ascii=False, indent=2, default=str)

        return response

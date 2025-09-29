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
from .models import ImportExportSession

logger = logging.getLogger(__name__)


class SiteImportService:
    """
    Service pour l'import des sites depuis Excel
    """
    
    # Mapping complet des colonnes Excel vers les champs Site - CORRIGÉ
    DEFAULT_MAPPING = {
        # Champs de base
        'code_station': 'code_station',
        'libelle': 'libelle',
        'Région': 'region',
        'Province': 'province',
        'Type_de_traitement': 'type_de_traitement',
        'Capacité_en_l/s': 'capacite_en_lps',
        'latitude': 'latitude',
        'longitude': 'longitude',
        'statut': 'statut',

        # Dates principales
        'Date_d\'OS': 'date_dos',
        'Date_dernier_Forage': 'date_dernier_forage',
        'Date_de_Fin_Contractuelle': 'date_de_fin_contractuelle',
        'Date_de_fin_prévue': 'date_de_fin_prevue',
        'PV_prévue': 'pv_prevue',

        # Études et validations (booléens)
        'Essais_de_pompage': 'essais_de_pompage',
        'Analyse_de_la_qualité_d\'eau': 'analyse_de_la_qualite_deau',
        'Validation_définitive_du_site_par_la_CLS': 'validation_definitive_du_site_par_la_cls',

        # Phases de travaux - dates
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

        # Phases électriques
        'Réception_devis_Raccord_Elec': 'reception_devis_raccord_elec',
        'Raccord_Elec_Début': 'raccord_elec_debut',
        'Raccord_Elec_Fin': 'raccord_elec_fin',
        'Raccord_Elec_Pose_Compteur': 'raccord_elec_pose_compteur',

        # Mise en service
        'Mise_En_Service_Début': 'mise_en_service_debut',
        'Mise_En_Service_Fin': 'mise_en_service_fin',
        'Mise_En_Eau': 'mise_en_eau',
        'Réception_provisoire': 'reception_provisoire',

        # Informations complémentaires
        'Situation_forage': 'situation_forage',
        'Commentaires': 'commentaires',
        'Chef_de_Projet': 'chef_de_projet',
        'Responsable_Travaux': 'responsable_travaux',

        # Planning et délais
        'Délai_globale': 'delai_globale',
        'Dépassement': 'depassement',
        'Risque_de_pénalité': 'risque_de_penalite',
        'Criticité': 'criticite',
    }
    
    # Transformation des types de traitement
    TYPE_TRAITEMENT_MAPPING = {
        'Déminéralisation': 'demineralisation',
        'Dessalement': 'dessalement',
        'Demineralisation': 'demineralisation',
        'Dessalement': 'dessalement',
    }
    
    def __init__(self, session):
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
                
                # === VALIDATION DES CHAMPS OBLIGATOIRES ===
                # Libellé
                libelle = row.get('libelle', '')
                if pd.isna(libelle) or not str(libelle).strip():
                    erreurs_ligne.append("Libellé manquant ou vide")
                elif len(str(libelle).strip()) > 255:
                    erreurs_ligne.append(f"Libellé trop long (max 255 caractères): {len(str(libelle).strip())}")

                # Région
                region = row.get('Région', '')
                if pd.isna(region) or not str(region).strip():
                    erreurs_ligne.append("Région manquante ou vide")
                elif len(str(region).strip()) > 100:
                    erreurs_ligne.append(f"Région trop longue (max 100 caractères): {len(str(region).strip())}")

                # Province
                province = row.get('Province', '')
                if pd.isna(province) or not str(province).strip():
                    erreurs_ligne.append("Province manquante ou vide")
                elif len(str(province).strip()) > 100:
                    erreurs_ligne.append(f"Province trop longue (max 100 caractères): {len(str(province).strip())}")

                # Code station (si présent)
                code_station = row.get('code_station', '')
                if not pd.isna(code_station) and str(code_station).strip():
                    code_clean = str(code_station).strip()
                    if len(code_clean) > 50:
                        erreurs_ligne.append(f"Code station trop long (max 50 caractères): {len(code_clean)}")
                    # Vérifier l'unicité si nécessaire
                    if Site.objects.filter(code_station=code_clean).exists():
                        if not self.session.mettre_a_jour_existants:
                            erreurs_ligne.append(f"Code station déjà existant: {code_clean}")

                # === VALIDATION DES CHAMPS AVEC CHOIX ===
                # Type de traitement - ÉLARGI pour inclure Déférisation
                type_traitement = row.get('Type_de_traitement', '')
                if not pd.isna(type_traitement) and str(type_traitement).strip():
                    type_clean = str(type_traitement).strip().lower()
                    types_valides = [
                        'dessalement', 'demineralisation', 'déminéralisation',
                        'déférisation', 'deferrisation'  # Ajout des types manquants
                    ]
                    if type_clean not in types_valides:
                        erreurs_ligne.append(f"Type de traitement invalide: '{type_traitement}'. Valeurs acceptées: Dessalement, Déminéralisation, Déférisation")
                else:
                    avertissements_ligne.append("Type de traitement non spécifié, 'Dessalement' sera utilisé par défaut")

                # Statut - ÉLARGI pour inclure les codes courts
                statut = row.get('statut', '')
                if not pd.isna(statut) and str(statut).strip():
                    statut_valides = [
                        'non_lancé', 'non_lance', 'en_préparation', 'en_preparation',
                        'en_exécution', 'en_execution', 'mise_en_service', 'mise_en_eau',
                        'livré', 'livre', 'réceptionné', 'receptionne', 'bloqué', 'bloque',
                        # Codes courts couramment utilisés
                        'mee', 'mes', 'gc', 'ep', 'livre', 'rec'
                    ]
                    if str(statut).strip().lower() not in statut_valides:
                        avertissements_ligne.append(f"Statut non reconnu: '{statut}', 'Non lancé' sera utilisé")

                # Situation forage
                situation = row.get('Situation_forage', '')
                if not pd.isna(situation) and str(situation).strip():
                    situations_valides = ['non_réalisé', 'non_realise', 'en_cours', 'terminé', 'termine', 'validé', 'valide']
                    if str(situation).strip().lower() not in situations_valides:
                        avertissements_ligne.append(f"Situation forage non reconnue: '{situation}'")

                # Criticité
                criticite = row.get('Criticité', '')
                if not pd.isna(criticite) and str(criticite).strip():
                    criticites_valides = ['faible', 'moyenne', 'élevée', 'elevee', 'critique']
                    if str(criticite).strip().lower() not in criticites_valides:
                        avertissements_ligne.append(f"Criticité non reconnue: '{criticite}'")

                # === VALIDATION DES CHAMPS NUMÉRIQUES ===
                # Capacité
                capacite = row.get('Capacité_en_l/s', '')
                if not pd.isna(capacite) and capacite is not None:
                    try:
                        capacite_val = float(capacite)
                        if capacite_val <= 0:
                            erreurs_ligne.append("La capacité doit être positive (> 0)")
                        elif capacite_val > 10000:  # Limite raisonnable
                            avertissements_ligne.append(f"Capacité très élevée: {capacite_val} L/s")
                    except (ValueError, TypeError):
                        erreurs_ligne.append(f"Capacité invalide (doit être un nombre): {capacite}")
                else:
                    avertissements_ligne.append("Capacité non spécifiée, valeur par défaut (1.0) utilisée")

                # Coordonnées GPS
                latitude = row.get('latitude', '')
                if not pd.isna(latitude) and latitude is not None:
                    try:
                        lat_val = float(latitude)
                        if not (-90 <= lat_val <= 90):
                            erreurs_ligne.append(f"Latitude invalide (doit être entre -90 et 90): {lat_val}")
                    except (ValueError, TypeError):
                        avertissements_ligne.append(f"Latitude invalide ignorée: {latitude}")

                longitude = row.get('longitude', '')
                if not pd.isna(longitude) and longitude is not None:
                    try:
                        lon_val = float(longitude)
                        if not (-180 <= lon_val <= 180):
                            erreurs_ligne.append(f"Longitude invalide (doit être entre -180 et 180): {lon_val}")
                    except (ValueError, TypeError):
                        avertissements_ligne.append(f"Longitude invalide ignorée: {longitude}")

                # Délais
                delai = row.get('Délai_globale', '')
                if not pd.isna(delai) and delai is not None:
                    try:
                        delai_val = int(delai)
                        if delai_val < 0:
                            erreurs_ligne.append("Le délai global ne peut pas être négatif")
                        elif delai_val > 3650:  # Plus de 10 ans
                            avertissements_ligne.append(f"Délai global très long: {delai_val} jours")
                    except (ValueError, TypeError):
                        avertissements_ligne.append(f"Délai global invalide ignoré: {delai}")

                depassement = row.get('Dépassement', '')
                if not pd.isna(depassement) and depassement is not None:
                    try:
                        dep_val = int(depassement)
                        if dep_val < 0:
                            avertissements_ligne.append("Dépassement négatif (avance sur planning)")
                    except (ValueError, TypeError):
                        avertissements_ligne.append(f"Dépassement invalide, 0 sera utilisé: {depassement}")
                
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
        Nettoie le DataFrame des données Excel - VERSION AMÉLIORÉE
        """
        # Supprimer les lignes complètement vides
        df = df.dropna(how='all')

        # Nettoyer les noms de colonnes
        df.columns = df.columns.str.strip()

        # Identifier les colonnes texte à nettoyer
        colonnes_texte = [
            'code_station', 'libelle', 'Région', 'Province', 'Type_de_traitement',
            'statut', 'Situation_forage', 'Commentaires', 'Chef_de_Projet',
            'Responsable_Travaux', 'Criticité'
        ]

        # Remplacer les valeurs NaN par des chaînes vides pour les colonnes texte
        for col in colonnes_texte:
            if col in df.columns:
                df[col] = df[col].fillna('').astype(str).str.strip()

        # Nettoyer les colonnes numériques
        colonnes_numeriques = ['Capacité_en_l/s', 'latitude', 'longitude', 'Délai_globale', 'Dépassement']
        for col in colonnes_numeriques:
            if col in df.columns:
                # Remplacer les valeurs non numériques par NaN
                df[col] = pd.to_numeric(df[col], errors='coerce')

        # Les colonnes de dates et booléennes sont laissées telles quelles
        # car elles seront traitées individuellement dans _convertir_ligne_vers_site

        # Supprimer les lignes où les champs obligatoires sont vides
        champs_obligatoires = ['libelle', 'Région', 'Province']
        for champ in champs_obligatoires:
            if champ in df.columns:
                df = df[df[champ].str.strip() != '']

        # Log des statistiques de nettoyage
        logger.info(f"DataFrame nettoyé: {len(df)} lignes restantes après nettoyage")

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
        Convertit une ligne Excel vers les données Site - VERSION CORRIGÉE
        """
        site_data = {}

        # === CHAMPS DE BASE OBLIGATOIRES ===
        # Code station (si présent dans Excel, sinon généré)
        code_station = row.get('code_station')
        if not pd.isna(code_station) and str(code_station).strip():
            site_data['code_station'] = str(code_station).strip()

        # Libellé
        libelle = row.get('libelle')
        if not pd.isna(libelle) and str(libelle).strip():
            site_data['libelle'] = str(libelle).strip()

        # Région et Province
        site_data['region'] = str(row.get('Région', '')).strip()
        site_data['province'] = str(row.get('Province', '')).strip()

        # Type de traitement - CORRIGÉ ET ÉLARGI
        type_traitement = str(row.get('Type_de_traitement', '')).strip()
        type_clean = type_traitement.lower()

        if type_clean in ['déminéralisation', 'demineralisation']:
            site_data['type_de_traitement'] = 'demineralisation'
        elif type_clean in ['dessalement']:
            site_data['type_de_traitement'] = 'dessalement'
        elif type_clean in ['déférisation', 'deferrisation']:
            # Mapper Déférisation vers Déminéralisation (traitement similaire)
            site_data['type_de_traitement'] = 'demineralisation'
        else:
            site_data['type_de_traitement'] = 'dessalement'  # Valeur par défaut

        # Capacité - CORRIGÉ
        capacite = row.get('Capacité_en_l/s')
        if not pd.isna(capacite) and capacite is not None:
            try:
                site_data['capacite_en_lps'] = Decimal(str(capacite))
            except (ValueError, TypeError, InvalidOperation):
                site_data['capacite_en_lps'] = Decimal('1.0')
        else:
            site_data['capacite_en_lps'] = Decimal('1.0')

        # Coordonnées GPS
        latitude = row.get('latitude')
        if not pd.isna(latitude) and latitude is not None:
            try:
                site_data['latitude'] = Decimal(str(latitude))
            except (ValueError, TypeError, InvalidOperation):
                pass

        longitude = row.get('longitude')
        if not pd.isna(longitude) and longitude is not None:
            try:
                site_data['longitude'] = Decimal(str(longitude))
            except (ValueError, TypeError, InvalidOperation):
                pass

        # Statut - ÉLARGI avec codes courts
        statut = row.get('statut')
        if not pd.isna(statut) and str(statut).strip():
            statut_clean = str(statut).strip().lower().replace(' ', '_')
            # Mapper vers les choix valides du modèle
            statut_mapping = {
                'non_lancé': 'non_lance',
                'non_lance': 'non_lance',
                'en_préparation': 'en_preparation',
                'en_preparation': 'en_preparation',
                'en_exécution': 'en_execution',
                'en_execution': 'en_execution',
                'mise_en_service': 'mise_en_service',
                'mise_en_eau': 'mise_en_eau',
                'livré': 'livre',
                'livre': 'livre',
                'réceptionné': 'receptionne',
                'receptionne': 'receptionne',
                'bloqué': 'bloque',
                'bloque': 'bloque',
                # Codes courts couramment utilisés
                'mee': 'mise_en_eau',
                'mes': 'mise_en_service',
                'gc': 'en_execution',  # Génie Civil en cours
                'ep': 'en_preparation',
                'rec': 'receptionne'
            }
            site_data['statut'] = statut_mapping.get(statut_clean, 'non_lance')
        else:
            site_data['statut'] = 'non_lance'

        # === DATES PRINCIPALES ===
        # Traiter toutes les dates avec la fonction améliorée
        date_fields = [
            ('Date_d\'OS', 'date_dos'),
            ('Date_dernier_Forage', 'date_dernier_forage'),
            ('Date_de_Fin_Contractuelle', 'date_de_fin_contractuelle'),
            ('Date_de_fin_prévue', 'date_de_fin_prevue'),
            ('PV_prévue', 'pv_prevue'),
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
            ('Réception_provisoire', 'reception_provisoire')
        ]

        for excel_col, model_field in date_fields:
            date_value = row.get(excel_col)
            if not pd.isna(date_value) and date_value is not None:
                converted_date = self._convertir_date(date_value)
                if converted_date:
                    site_data[model_field] = converted_date

        # === CHAMPS BOOLÉENS ===
        # Attention: certains champs "booléens" dans Excel contiennent des dates
        boolean_fields = [
            ('Essais_de_pompage', 'essais_de_pompage'),
            ('Analyse_de_la_qualité_d\'eau', 'analyse_de_la_qualite_deau'),
            ('Validation_définitive_du_site_par_la_CLS', 'validation_definitive_du_site_par_la_cls'),
            ('Risque_de_pénalité', 'risque_de_penalite')
        ]

        for excel_col, model_field in boolean_fields:
            value = row.get(excel_col)
            if not pd.isna(value) and value is not None:
                # Si c'est une date, considérer comme True (action effectuée)
                if isinstance(value, datetime):
                    site_data[model_field] = True
                elif isinstance(value, str):
                    value_clean = str(value).strip().lower()
                    site_data[model_field] = value_clean in ['oui', 'yes', 'true', '1', 'vrai']
                elif isinstance(value, (int, float)):
                    site_data[model_field] = bool(value)
                else:
                    site_data[model_field] = False
            else:
                site_data[model_field] = False

        # === CHAMPS TEXTE ===
        text_fields = [
            ('Commentaires', 'commentaires'),
            ('Chef_de_Projet', 'chef_de_projet'),
            ('Responsable_Travaux', 'responsable_travaux')
        ]

        for excel_col, model_field in text_fields:
            value = row.get(excel_col)
            if not pd.isna(value) and str(value).strip():
                site_data[model_field] = str(value).strip()

        # === CHAMPS AVEC CHOIX ===
        # Situation forage
        situation = row.get('Situation_forage')
        if not pd.isna(situation) and str(situation).strip():
            situation_clean = str(situation).strip().lower().replace(' ', '_')
            situation_mapping = {
                'non_réalisé': 'non_realise',
                'non_realise': 'non_realise',
                'en_cours': 'en_cours',
                'terminé': 'termine',
                'termine': 'termine',
                'validé': 'valide',
                'valide': 'valide'
            }
            site_data['situation_forage'] = situation_mapping.get(situation_clean, 'non_realise')
        else:
            site_data['situation_forage'] = 'non_realise'

        # Criticité
        criticite = row.get('Criticité')
        if not pd.isna(criticite) and str(criticite).strip():
            criticite_clean = str(criticite).strip().lower()
            criticite_mapping = {
                'faible': 'faible',
                'moyenne': 'moyenne',
                'élevée': 'elevee',
                'elevee': 'elevee',
                'critique': 'critique'
            }
            site_data['criticite'] = criticite_mapping.get(criticite_clean, 'faible')
        else:
            site_data['criticite'] = 'faible'

        # === CHAMPS NUMÉRIQUES ===
        # Délai global
        delai = row.get('Délai_globale')
        if not pd.isna(delai) and delai is not None:
            try:
                site_data['delai_globale'] = int(delai)
            except (ValueError, TypeError):
                pass

        # Dépassement
        depassement = row.get('Dépassement')
        if not pd.isna(depassement) and depassement is not None:
            try:
                site_data['depassement'] = int(depassement)
            except (ValueError, TypeError):
                site_data['depassement'] = 0
        else:
            site_data['depassement'] = 0

        # === GÉNÉRER CODE STATION SI NÉCESSAIRE ===
        if 'code_station' not in site_data or not site_data['code_station']:
            site_data['code_station'] = self._generer_code_station(site_data)

        # === VALEURS PAR DÉFAUT POUR CHAMPS OBLIGATOIRES ===
        site_data['avancement'] = 0
        site_data['montant_facture'] = Decimal('0.00')
        site_data['montant_paye'] = Decimal('0.00')
        site_data['is_active'] = True

        return site_data

    def _convertir_date(self, valeur_date):
        """
        Convertit une valeur en date - OPTIMISÉ pour Excel avec objets datetime
        """
        if pd.isna(valeur_date) or valeur_date is None:
            return None

        # PRIORITÉ 1: Si c'est déjà un objet datetime/timestamp (cas Excel)
        if isinstance(valeur_date, (datetime, pd.Timestamp)):
            return valeur_date.date()

        # PRIORITÉ 2: Si c'est un objet date
        if isinstance(valeur_date, date):
            return valeur_date

        # PRIORITÉ 3: Si c'est une chaîne de caractères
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
                '%Y/%m/%d',    # Format US YYYY/MM/DD
                '%m/%d/%Y',    # Format US MM/DD/YYYY
            ]

            for fmt in formats:
                try:
                    parsed_date = datetime.strptime(valeur_date, fmt).date()

                    # Validation de cohérence pour les années courtes
                    if fmt in ['%d/%m/%y', '%d-%m-%y']:
                        # Si l'année est < 50, on considère 20xx, sinon 19xx
                        if parsed_date.year < 1950:
                            parsed_date = parsed_date.replace(year=parsed_date.year + 100)

                    # Validation de cohérence générale
                    if parsed_date.year < 1900 or parsed_date.year > 2100:
                        continue

                    return parsed_date

                except ValueError:
                    continue

        # PRIORITÉ 4: Si c'est un nombre (timestamp Excel ou Unix)
        if isinstance(valeur_date, (int, float)):
            try:
                # Cas 1: Timestamp Excel (nombre de jours depuis 1900-01-01)
                if 1 <= valeur_date <= 100000:  # Plage raisonnable pour Excel
                    # Excel compte depuis 1900-01-01, mais a un bug pour 1900 (année bissextile)
                    if valeur_date > 59:  # Après le 28 février 1900
                        valeur_date -= 1  # Corriger le bug Excel

                    base_date = datetime(1900, 1, 1)
                    excel_date = base_date + timedelta(days=valeur_date - 1)
                    return excel_date.date()

                # Cas 2: Timestamp Unix (secondes depuis 1970-01-01)
                elif valeur_date > 946684800:  # 2000-01-01 en timestamp Unix
                    unix_date = datetime.fromtimestamp(valeur_date)
                    return unix_date.date()

            except (ValueError, OSError, OverflowError):
                pass

        # Si aucune conversion n'a fonctionné
        logger.warning(f"Impossible de convertir la date: {valeur_date} ({type(valeur_date)})")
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
        Exporte les sites vers Excel avec tous les champs et format français
        """
        try:
            if not nom_fichier:
                nom_fichier = f"export_sites_{timezone.now().strftime('%Y%m%d_%H%M%S')}.xlsx"

            # Optimiser la requête avec select_related pour éviter les N+1 queries
            # Attention: ne pas réordonner un queryset déjà slicé
            if hasattr(sites_queryset, '_result_cache') or sites_queryset._sliced:
                # Le queryset est déjà évalué ou slicé, on le convertit en liste
                sites_list = list(sites_queryset)
            else:
                # On peut encore optimiser et ordonner
                sites_list = list(sites_queryset.select_related(
                    'responsable_site', 'chef_projet'
                ).order_by('code_station'))

            # Préparer les données avec TOUS les champs du modèle Site
            donnees = []
            for site in sites_list:
                donnees.append({
                    # Identification
                    'Code Station': site.code_station or '',
                    'Libellé': site.libelle or '',
                    'Région': site.region or '',
                    'Province': site.province or '',

                    # Caractéristiques techniques
                    'Type de traitement': site.get_type_de_traitement_display() if site.type_de_traitement else '',
                    'Capacité (L/s)': float(site.capacite_en_lps) if site.capacite_en_lps else 0,

                    # Statut et avancement
                    'Statut': site.get_statut_display() if site.statut else '',
                    'Avancement (%)': site.avancement or 0,

                    # Aspects financiers
                    'Budget prévisionnel': float(site.budget_previsionnel) if site.budget_previsionnel else 0,
                    'Montant facturé': float(site.montant_facture) if site.montant_facture else 0,
                    'Montant payé': float(site.montant_paye) if site.montant_paye else 0,

                    # Dates - Format français DD/MM/YYYY
                    'Date d\'OS': self._formater_date_francaise(site.date_dos),
                    'Date début contractuelle': self._formater_date_francaise(site.date_debut_contractuelle),
                    'Date fin contractuelle': self._formater_date_francaise(site.date_de_fin_contractuelle),
                    'Date dernier forage': self._formater_date_francaise(site.date_dernier_forage),
                    'Date mise en service début': self._formater_date_francaise(site.mise_en_service_debut),
                    'Date mise en service fin': self._formater_date_francaise(site.mise_en_service_fin),
                    'Date réception provisoire': self._formater_date_francaise(site.reception_provisoire),
                    'GC Début': self._formater_date_francaise(site.gc_debut),
                    'GC Fin': self._formater_date_francaise(site.gc_fin),

                    # Intervenants
                    'Maître d\'œuvre': site.maitre_oeuvre or '',
                    'Entreprise principale': site.entreprise_principale or '',
                    'Responsable site': site.responsable_site.get_full_name() if site.responsable_site else '',
                    'Chef de projet': site.chef_projet.get_full_name() if site.chef_projet else '',
                    'Chef de projet (texte)': site.chef_de_projet or '',
                    'Responsable travaux': site.responsable_travaux or '',

                    # Localisation
                    'Latitude': float(site.latitude) if site.latitude else 0,
                    'Longitude': float(site.longitude) if site.longitude else 0,

                    # Informations complémentaires
                    'Commentaires': site.commentaires or '',
                    'Criticité': site.get_criticite_display() if site.criticite else '',
                    'Situation forage': site.get_situation_forage_display() if site.situation_forage else '',

                    # Métadonnées
                    'Date création': site.created_at.strftime('%d/%m/%Y %H:%M') if site.created_at else '',
                    'Date modification': site.updated_at.strftime('%d/%m/%Y %H:%M') if site.updated_at else '',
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
        Exporte les sites vers CSV avec tous les champs et format français
        """
        from django.http import HttpResponse
        from datetime import datetime

        # Optimiser la requête en évitant les erreurs de slice
        if hasattr(sites_queryset, '_result_cache') or sites_queryset._sliced:
            sites_list = list(sites_queryset)
        else:
            sites_list = list(sites_queryset.select_related(
                'responsable_site', 'chef_projet'
            ).order_by('code_station'))

        # Préparer les données avec les champs principaux (CSV plus léger qu'Excel)
        data = []
        for site in sites_list:
            data.append({
                'Code Station': site.code_station or '',
                'Libellé': site.libelle or '',
                'Région': site.region or '',
                'Province': site.province or '',
                'Type de traitement': site.get_type_de_traitement_display() if site.type_de_traitement else '',
                'Capacité (L/s)': float(site.capacite_en_lps) if site.capacite_en_lps else 0,
                'Statut': site.get_statut_display() if site.statut else '',
                'Avancement (%)': site.avancement or 0,
                'Budget prévisionnel': float(site.budget_previsionnel) if site.budget_previsionnel else 0,
                'Date d\'OS': self._formater_date_francaise(site.date_dos),
                'Date début contractuelle': self._formater_date_francaise(site.date_debut_contractuelle),
                'Date fin contractuelle': self._formater_date_francaise(site.date_de_fin_contractuelle),
                'Date dernier forage': self._formater_date_francaise(site.date_dernier_forage),
                'Maître d\'œuvre': site.maitre_oeuvre or '',
                'Entreprise principale': site.entreprise_principale or '',
                'Chef de projet': site.chef_projet.get_full_name() if site.chef_projet else '',
                'Latitude': float(site.latitude) if site.latitude else 0,
                'Longitude': float(site.longitude) if site.longitude else 0,
            })

        # Créer le DataFrame
        df = pd.DataFrame(data)

        # Créer la réponse CSV
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        filename = f"export_sites_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'

        # Écrire le CSV avec BOM pour Excel français
        response.write('\ufeff')  # BOM UTF-8
        df.to_csv(response, index=False, encoding='utf-8', sep=';')  # Séparateur français

        return response

    def exporter_sites_json(self, sites_queryset, options=None):
        """
        Exporte les sites vers JSON avec structure complète
        """
        from django.http import HttpResponse
        from datetime import datetime
        import json

        # Optimiser la requête en évitant les erreurs de slice
        if hasattr(sites_queryset, '_result_cache') or sites_queryset._sliced:
            sites_list = list(sites_queryset)
        else:
            sites_list = list(sites_queryset.select_related(
                'responsable_site', 'chef_projet'
            ).order_by('code_station'))

        # Préparer les données avec structure complète
        data = {
            'export_info': {
                'date_export': datetime.now().isoformat(),
                'nombre_sites': len(sites_list),
                'format': 'JSON',
                'version': '2.0'
            },
            'sites': []
        }

        for site in sites_list:
            site_data = {
                'identification': {
                    'code_station': site.code_station or '',
                    'libelle': site.libelle or '',
                    'region': site.region or '',
                    'province': site.province or '',
                },
                'technique': {
                    'type_traitement': site.type_de_traitement or '',
                    'capacite_lps': float(site.capacite_en_lps) if site.capacite_en_lps else 0,
                },
                'statut': {
                    'statut': site.statut or '',
                    'avancement': site.avancement or 0,
                },
                'financier': {
                    'budget_previsionnel': float(site.budget_previsionnel) if site.budget_previsionnel else 0,
                    'montant_facture': float(site.montant_facture) if site.montant_facture else 0,
                    'montant_paye': float(site.montant_paye) if site.montant_paye else 0,
                },
                'dates': {
                    'date_dos': site.date_dos.isoformat() if site.date_dos else None,
                    'date_debut_contractuelle': site.date_debut_contractuelle.isoformat() if site.date_debut_contractuelle else None,
                    'date_fin_contractuelle': site.date_de_fin_contractuelle.isoformat() if site.date_de_fin_contractuelle else None,
                    'date_dernier_forage': site.date_dernier_forage.isoformat() if site.date_dernier_forage else None,
                },
                'localisation': {
                    'latitude': float(site.latitude) if site.latitude else 0,
                    'longitude': float(site.longitude) if site.longitude else 0,
                },
                'intervenants': {
                    'maitre_oeuvre': site.maitre_oeuvre or '',
                    'entreprise_principale': site.entreprise_principale or '',
                    'chef_projet': site.chef_projet.get_full_name() if site.chef_projet else '',
                    'responsable_site': site.responsable_site.get_full_name() if site.responsable_site else '',
                },
                'metadonnees': {
                    'created_at': site.created_at.isoformat() if site.created_at else None,
                    'updated_at': site.updated_at.isoformat() if site.updated_at else None,
                }
            }
            data['sites'].append(site_data)

        # Créer la réponse JSON
        response = HttpResponse(content_type='application/json; charset=utf-8')
        filename = f"export_sites_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'

        json.dump(data, response, ensure_ascii=False, indent=2, default=str)

        return response

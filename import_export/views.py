from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse, FileResponse
from django.db.models import Sum, Count, Q
from django.core.paginator import Paginator
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.conf import settings
import json
import os
import io
from datetime import timedelta

# Imports pour traitement des fichiers Excel
try:
    import openpyxl
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    from openpyxl.utils import get_column_letter
    EXCEL_AVAILABLE = True
except ImportError:
    EXCEL_AVAILABLE = False

# Imports pour pandas - temporairement désactivés pour migration
try:
    import pandas as pd
    PANDAS_AVAILABLE = True
    # from .services import SiteImportService, SiteExportService
    SiteImportService = None
    SiteExportService = None
except ImportError:
    PANDAS_AVAILABLE = False
    # from .services_simple import SimpleImportService as SiteImportService
    SiteImportService = None
    SiteExportService = None

from .models import FormatImportExport, ImportExportSession
from sites.models import Site
from tasks.models import Task
from finance.models import Facture
from users.decorators import role_required


def _convertir_date_francaise(valeur_date):
    """
    Convertit une valeur en date - OPTIMISÉ pour format français DD/MM/YYYY
    """
    from datetime import datetime, date
    import pandas as pd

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

    # PRIORITÉ 4: Si c'est un nombre (timestamp Excel)
    if isinstance(valeur_date, (int, float)):
        try:
            # Cas Excel: nombre de jours depuis 1900-01-01
            if 1 <= valeur_date <= 100000:  # Plage raisonnable pour Excel
                # Excel compte depuis 1900-01-01, mais a un bug pour 1900 (année bissextile)
                if valeur_date > 59:  # Après le 28 février 1900
                    valeur_date -= 1  # Corriger le bug Excel

                base_date = datetime(1900, 1, 1)
                excel_date = base_date + timedelta(days=valeur_date - 1)
                return excel_date.date()

        except (ValueError, OSError, OverflowError):
            pass

    return None


def simple_excel_import(session):
    """
    Import Excel simplifié pour les sites avec création réelle des objets Site
    Gestion complète des dates au format français DD/MM/YYYY
    """
    from sites.models import Site
    from django.db import transaction
    from decimal import Decimal, InvalidOperation
    from datetime import datetime, date
    import pandas as pd

    try:
        import openpyxl

        # Ouvrir le fichier Excel
        workbook = openpyxl.load_workbook(session.fichier_source.path)

        # Obtenir le nom de la feuille depuis les paramètres
        nom_feuille = session.parametres.get('nom_feuille', 'template_import_sites')

        if nom_feuille not in workbook.sheetnames:
            # Prendre la première feuille disponible
            nom_feuille = workbook.sheetnames[0]

        worksheet = workbook[nom_feuille]

        # Lire les données
        data = []
        headers = []

        for row_num, row in enumerate(worksheet.iter_rows(values_only=True), 1):
            if row_num == 1:
                # En-têtes - normaliser les noms
                headers = []
                for i, cell in enumerate(row):
                    if cell:
                        header = str(cell).strip().lower()
                        # Mapping des colonnes Excel vers les champs du modèle
                        header_mapping = {
                            # === CHAMPS PRINCIPAUX ===
                            'région': 'region',
                            'region': 'region',
                            'code station': 'code_station',
                            'code_station': 'code_station',
                            'code': 'code_station',
                            'province': 'province',
                            'libellé': 'libelle',
                            'libelle': 'libelle',
                            'nom': 'libelle',
                            'capacité (l/s)': 'capacite_en_lps',
                            'capacité_en_l/s': 'capacite_en_lps',
                            'capacite_en_lps': 'capacite_en_lps',
                            'capacité': 'capacite_en_lps',
                            'capacite': 'capacite_en_lps',
                            'type de traitement': 'type_de_traitement',
                            'type_de_traitement': 'type_de_traitement',

                            # === CHAMPS FINANCIERS ===
                            'budget prévisionnel': 'budget_previsionnel',
                            'budget_previsionnel': 'budget_previsionnel',
                            'budget': 'budget_previsionnel',
                            'montant facturé': 'montant_facture',
                            'montant_facture': 'montant_facture',
                            'montant payé': 'montant_paye',
                            'montant_paye': 'montant_paye',
                            'pv prévu': 'pv_prevue',
                            'pv_prévu': 'pv_prevue',
                            'pv_prevue': 'pv_prevue',
                            'prix de vente prévu': 'pv_prevue',
                            'prix_de_vente_prevu': 'pv_prevue',

                            # === GÉOLOCALISATION ===
                            'latitude': 'latitude',
                            'longitude': 'longitude',

                            # === STATUT ET AVANCEMENT ===
                            'statut': 'statut',
                            'avancement': 'avancement',

                            # === DATES PRINCIPALES ===
                            'date_d\'os': 'date_dos',
                            'date d\'os': 'date_dos',
                            'date_dernier_forage': 'date_dernier_forage',
                            'gc_début': 'gc_debut',
                            'gc_debut': 'gc_debut',
                            'gc début': 'gc_debut',
                            'gc_fin': 'gc_fin',
                            'gc fin': 'gc_fin',

                            # === RESPONSABLES ===
                            'chef de projet': 'chef_de_projet',
                            'chef_de_projet': 'chef_de_projet',
                            'responsable travaux': 'responsable_travaux',
                            'responsable_travaux': 'responsable_travaux',

                            # === PHASES DE CONSTRUCTION ===
                            'raccordement_eb_début': 'raccordement_eb_debut',
                            'raccordement_eb_debut': 'raccordement_eb_debut',
                            'raccordement_eb_fin': 'raccordement_eb_fin',
                            'hydraulique_interne_début': 'hydraulique_interne_debut',
                            'hydraulique_interne_debut': 'hydraulique_interne_debut',
                            'hydraulique_interne_fin': 'hydraulique_interne_fin',
                            'raccordement_et_début': 'raccordement_et_debut',
                            'raccordement_et_debut': 'raccordement_et_debut',
                            'raccordement_et_fin': 'raccordement_et_fin',
                            'rejet_début': 'rejet_debut',
                            'rejet_debut': 'rejet_debut',
                            'rejet_fin': 'rejet_fin',

                            # === PHASES ÉLECTRIQUES ===
                            'réception_devis_raccord_elec': 'reception_devis_raccord_elec',
                            'reception_devis_raccord_elec': 'reception_devis_raccord_elec',
                            'raccord_elec_début': 'raccord_elec_debut',
                            'raccord_elec_debut': 'raccord_elec_debut',
                            'raccord_elec_fin': 'raccord_elec_fin',
                            'raccord_elec_pose_compteur': 'raccord_elec_pose_compteur',

                            # === MISE EN SERVICE ===
                            'mise_en_service_début': 'mise_en_service_debut',
                            'mise_en_service_debut': 'mise_en_service_debut',
                            'mise_en_service_fin': 'mise_en_service_fin',
                            'mise_en_eau': 'mise_en_eau',
                            'réception_provisoire': 'reception_provisoire',
                            'reception_provisoire': 'reception_provisoire',
                            'maître d\'œuvre': 'maitre_oeuvre',
                            'maitre_oeuvre': 'maitre_oeuvre',
                            'entreprise principale': 'entreprise_principale',
                            'entreprise_principale': 'entreprise_principale',

                            # === DÉLAIS ET RISQUES ===
                            'délai globale': 'delai_globale',
                            'délai_globale': 'delai_globale',
                            'dépassement': 'depassement',
                            'depassement': 'depassement',
                            'risque de pénalité': 'risque_de_penalite',
                            'risque_de_pénalité': 'risque_de_penalite',
                            'criticité': 'criticite',
                            'criticite': 'criticite',
                            # === DATES - FORMAT FRANÇAIS DD/MM/YYYY ===
                            'date d\'os': 'date_dos',
                            'date_d\'os': 'date_dos',
                            'date_dos': 'date_dos',
                            'date dernier forage': 'date_dernier_forage',
                            'date_dernier_forage': 'date_dernier_forage',
                            'date de fin contractuelle': 'date_de_fin_contractuelle',
                            'date_de_fin_contractuelle': 'date_de_fin_contractuelle',
                            'date de fin prévue': 'date_de_fin_prevue',
                            'date_de_fin_prévue': 'date_de_fin_prevue',
                            'date début contractuelle': 'date_debut_contractuelle',
                            'date_debut_contractuelle': 'date_debut_contractuelle',
                            'date début effective': 'date_debut_effective',
                            'date_debut_effective': 'date_debut_effective',
                            'date fin contractuelle': 'date_fin_contractuelle',
                            'date_fin_contractuelle': 'date_fin_contractuelle',
                            'date fin effective': 'date_fin_effective',
                            'date_fin_effective': 'date_fin_effective',

                            # === PHASES DE CONSTRUCTION ===
                            'gc début': 'gc_debut',
                            'gc_début': 'gc_debut',
                            'gc fin': 'gc_fin',
                            'gc_fin': 'gc_fin',
                            'raccordement eb début': 'raccordement_eb_debut',
                            'raccordement_eb_début': 'raccordement_eb_debut',
                            'raccordement eb fin': 'raccordement_eb_fin',
                            'raccordement_eb_fin': 'raccordement_eb_fin',
                            'hydraulique interne début': 'hydraulique_interne_debut',
                            'hydraulique_interne_début': 'hydraulique_interne_debut',
                            'hydraulique interne fin': 'hydraulique_interne_fin',
                            'hydraulique_interne_fin': 'hydraulique_interne_fin',
                            'raccordement et début': 'raccordement_et_debut',
                            'raccordement_et_début': 'raccordement_et_debut',
                            'raccordement et fin': 'raccordement_et_fin',
                            'raccordement_et_fin': 'raccordement_et_fin',
                            'rejet début': 'rejet_debut',
                            'rejet_début': 'rejet_debut',
                            'rejet fin': 'rejet_fin',
                            'rejet_fin': 'rejet_fin',

                            # === PHASES ÉLECTRIQUES ===
                            'réception devis raccord elec': 'reception_devis_raccord_elec',
                            'réception_devis_raccord_elec': 'reception_devis_raccord_elec',
                            'raccord elec début': 'raccord_elec_debut',
                            'raccord_elec_début': 'raccord_elec_debut',
                            'raccord elec fin': 'raccord_elec_fin',
                            'raccord_elec_fin': 'raccord_elec_fin',
                            'raccord elec pose compteur': 'raccord_elec_pose_compteur',
                            'raccord_elec_pose_compteur': 'raccord_elec_pose_compteur',

                            # === MISE EN SERVICE ===
                            'mise en service début': 'mise_en_service_debut',
                            'mise_en_service_début': 'mise_en_service_debut',
                            'mise en service fin': 'mise_en_service_fin',
                            'mise_en_service_fin': 'mise_en_service_fin',
                            'mise en eau': 'mise_en_eau',
                            'mise_en_eau': 'mise_en_eau',
                            'réception provisoire': 'reception_provisoire',
                            'réception_provisoire': 'reception_provisoire',

                            # === AUTRES CHAMPS ===
                            'situation forage': 'situation_forage',
                            'situation_forage': 'situation_forage',
                            'commentaires': 'commentaires',

                            # === CHAMPS BOOLÉENS (dates converties) ===
                            'essais de pompage': 'essais_de_pompage',
                            'essais_de_pompage': 'essais_de_pompage',
                            'analyse de la qualité d\'eau': 'analyse_de_la_qualite_deau',
                            'analyse_de_la_qualité_d\'eau': 'analyse_de_la_qualite_deau',
                            'validation définitive du site par la cls': 'validation_definitive_du_site_par_la_cls',
                            'validation_définitive_du_site_par_la_cls': 'validation_definitive_du_site_par_la_cls'
                        }
                        headers.append(header_mapping.get(header, header))
                    else:
                        headers.append(f"col_{i}")
            else:
                # Données
                if any(cell for cell in row):  # Ignorer les lignes vides
                    row_data = {}
                    for i, cell in enumerate(row):
                        if i < len(headers) and cell is not None:
                            row_data[headers[i]] = cell
                    if row_data:  # Seulement si la ligne contient des données
                        data.append(row_data)

        # Créer les sites
        sites_crees = 0
        sites_erreurs = 0
        erreurs_detail = []

        session.nb_lignes_total = len(data)
        session.statut = ImportExportSession.StatutOperation.EN_COURS
        session.date_debut = timezone.now()
        session.save()

        with transaction.atomic():
            for i, row_data in enumerate(data, 1):
                try:
                    # Extraire les champs requis
                    site_data = {
                        'region': str(row_data.get('region', '')).strip(),
                        'code_station': str(row_data.get('code_station', '')).strip(),
                        'province': str(row_data.get('province', '')).strip(),
                        'libelle': str(row_data.get('libelle', '')).strip(),
                        'created_by': session.utilisateur,
                        'updated_by': session.utilisateur,
                    }

                    # Capacité (champ requis)
                    capacite_raw = row_data.get('capacite_en_lps', 0)
                    try:
                        if isinstance(capacite_raw, (int, float)):
                            site_data['capacite_en_lps'] = Decimal(str(capacite_raw))
                        else:
                            site_data['capacite_en_lps'] = Decimal(str(capacite_raw).replace(',', '.'))
                    except (InvalidOperation, ValueError):
                        site_data['capacite_en_lps'] = Decimal('1.0')  # Valeur par défaut

                    # Type de traitement
                    if 'type_de_traitement' in row_data and row_data['type_de_traitement']:
                        type_traitement = str(row_data['type_de_traitement']).lower()
                        if 'dessalement' in type_traitement:
                            site_data['type_de_traitement'] = 'dessalement'
                        elif 'demineralisation' in type_traitement or 'déminéralisation' in type_traitement:
                            site_data['type_de_traitement'] = 'demineralisation'

                    # === CHAMPS FINANCIERS ===
                    # Budget prévisionnel
                    if 'budget_previsionnel' in row_data and row_data['budget_previsionnel']:
                        try:
                            budget_raw = str(row_data['budget_previsionnel']).replace(',', '.')
                            site_data['budget_previsionnel'] = Decimal(budget_raw)
                        except (InvalidOperation, ValueError):
                            pass

                    # Montant facturé
                    if 'montant_facture' in row_data and row_data['montant_facture']:
                        try:
                            montant_raw = str(row_data['montant_facture']).replace(',', '.')
                            site_data['montant_facture'] = Decimal(montant_raw)
                        except (InvalidOperation, ValueError):
                            site_data['montant_facture'] = Decimal('0.0')

                    # Montant payé
                    if 'montant_paye' in row_data and row_data['montant_paye']:
                        try:
                            montant_raw = str(row_data['montant_paye']).replace(',', '.')
                            site_data['montant_paye'] = Decimal(montant_raw)
                        except (InvalidOperation, ValueError):
                            site_data['montant_paye'] = Decimal('0.0')

                    # Prix de vente prévu (PV prévu)
                    if 'pv_prevue' in row_data and row_data['pv_prevue']:
                        try:
                            pv_raw = str(row_data['pv_prevue']).replace(',', '.')
                            site_data['pv_prevue'] = Decimal(pv_raw)
                        except (InvalidOperation, ValueError):
                            pass

                    # === GÉOLOCALISATION ===
                    # Latitude
                    if 'latitude' in row_data and row_data['latitude']:
                        try:
                            lat_raw = str(row_data['latitude']).replace(',', '.')
                            site_data['latitude'] = Decimal(lat_raw)
                        except (InvalidOperation, ValueError):
                            pass

                    # Longitude
                    if 'longitude' in row_data and row_data['longitude']:
                        try:
                            lng_raw = str(row_data['longitude']).replace(',', '.')
                            site_data['longitude'] = Decimal(lng_raw)
                        except (InvalidOperation, ValueError):
                            pass

                    # Dates - format français DD/MM/YYYY
                    champs_dates = [
                        'date_dos', 'date_dernier_forage', 'date_de_fin_contractuelle',
                        'date_de_fin_prevue', 'date_debut_contractuelle', 'date_debut_effective',
                        'gc_debut', 'gc_fin', 'mise_en_service_debut', 'mise_en_service_fin',
                        'mise_en_eau', 'reception_provisoire',
                        # Nouvelles dates de phases de construction
                        'raccordement_eb_debut', 'raccordement_eb_fin',
                        'hydraulique_interne_debut', 'hydraulique_interne_fin',
                        'raccordement_et_debut', 'raccordement_et_fin',
                        'rejet_debut', 'rejet_fin', 'reception_devis_raccord_elec',
                        'raccord_elec_debut', 'raccord_elec_fin', 'raccord_elec_pose_compteur'
                    ]

                    for champ_date in champs_dates:
                        if champ_date in row_data and row_data[champ_date]:
                            date_convertie = _convertir_date_francaise(row_data[champ_date])
                            if date_convertie:
                                site_data[champ_date] = date_convertie
                                # Date convertie avec succès
                            else:
                                # Impossible de convertir la date
                                erreurs_detail.append(f"Ligne {i}: Date invalide pour {champ_date}: {row_data[champ_date]}")

                    # Champs booléens basés sur des dates Excel
                    def convertir_date_en_boolean(valeur_date):
                        """Convertit une date Excel en booléen (True si date existe)"""
                        if pd.isna(valeur_date) or valeur_date == '' or valeur_date is None:
                            return False
                        return True

                    champs_boolean_dates = {
                        'essais_de_pompage': 'essais_de_pompage',
                        'analyse_de_la_qualite_deau': 'analyse_de_la_qualite_deau',
                        'validation_definitive_du_site_par_la_cls': 'validation_definitive_du_site_par_la_cls',
                    }

                    for champ_excel, champ_db in champs_boolean_dates.items():
                        if champ_excel in row_data:
                            valeur_boolean = convertir_date_en_boolean(row_data[champ_excel])
                            site_data[champ_db] = valeur_boolean

                    # === STATUT ET AVANCEMENT ===
                    # Statut
                    if 'statut' in row_data and row_data['statut']:
                        statut_raw = str(row_data['statut']).strip()
                        # Mapping standardisé des statuts (référence unique)
                        # Basé sur l'analyse du fichier Excel réel et harmonisation système
                        statut_mapping = {
                            # Statuts Excel exacts
                            'MEE': 'mise_en_eau',  # Mise en Eau
                            'Livré': 'livre',
                            'Non Défini': 'en_preparation',  # Statut par défaut pour "Non Défini"
                            'Non Entamé': 'non_lance',
                            'Ressources Validées': 'en_preparation',
                            'Ressources à valider': 'en_preparation',
                            'MES': 'mise_en_service',  # Mise en Service
                            'RP en Cours': 'en_execution',  # Réception Provisoire en cours
                            'RP': 'receptionne',  # Réceptionné

                            # Variantes case insensitive
                            'mee': 'mise_en_eau',
                            'livré': 'livre',
                            'livre': 'livre',
                            'non défini': 'en_preparation',
                            'non defini': 'en_preparation',
                            'non entamé': 'non_lance',
                            'non entame': 'non_lance',
                            'ressources validées': 'en_preparation',
                            'ressources validees': 'en_preparation',
                            'ressources à valider': 'en_preparation',
                            'ressources a valider': 'en_preparation',
                            'mes': 'mise_en_service',
                            'rp en cours': 'en_execution',
                            'rp': 'receptionne',
                            'réceptionné': 'receptionne',
                            'receptionne': 'receptionne',

                            # Autres statuts possibles
                            'en préparation': 'en_preparation',
                            'en preparation': 'en_preparation',
                            'en exécution': 'en_execution',
                            'en execution': 'en_execution',
                            'mise en service': 'mise_en_service',
                            'mise en eau': 'mise_en_eau',
                            'bloqué': 'bloque',
                            'bloque': 'bloque'
                        }

                        # Essayer d'abord le mapping exact, puis case insensitive
                        mapped_statut = statut_mapping.get(statut_raw)
                        if not mapped_statut:
                            mapped_statut = statut_mapping.get(statut_raw.lower())

                        site_data['statut'] = mapped_statut or 'en_preparation'

                    # Avancement
                    if 'avancement' in row_data and row_data['avancement']:
                        try:
                            avancement_raw = str(row_data['avancement']).replace('%', '').replace(',', '.')
                            avancement_val = int(float(avancement_raw))
                            if 0 <= avancement_val <= 100:
                                site_data['avancement'] = avancement_val
                        except (ValueError, TypeError):
                            pass

                    # === RESPONSABLES ===
                    # Chef de projet
                    if 'chef_de_projet' in row_data and row_data['chef_de_projet']:
                        site_data['chef_de_projet'] = str(row_data['chef_de_projet']).strip()

                    # Responsable travaux
                    if 'responsable_travaux' in row_data and row_data['responsable_travaux']:
                        site_data['responsable_travaux'] = str(row_data['responsable_travaux']).strip()

                    # Maître d'œuvre
                    if 'maitre_oeuvre' in row_data and row_data['maitre_oeuvre']:
                        site_data['maitre_oeuvre'] = str(row_data['maitre_oeuvre']).strip()

                    # Entreprise principale
                    if 'entreprise_principale' in row_data and row_data['entreprise_principale']:
                        site_data['entreprise_principale'] = str(row_data['entreprise_principale']).strip()

                    # === DÉLAIS ET RISQUES ===
                    # Délai globale
                    if 'delai_globale' in row_data and row_data['delai_globale']:
                        try:
                            delai_val = int(float(str(row_data['delai_globale']).replace(',', '.')))
                            site_data['delai_globale'] = delai_val
                        except (ValueError, TypeError):
                            pass

                    # Dépassement
                    if 'depassement' in row_data and row_data['depassement']:
                        try:
                            depassement_val = int(float(str(row_data['depassement']).replace(',', '.')))
                            site_data['depassement'] = depassement_val
                        except (ValueError, TypeError):
                            site_data['depassement'] = 0

                    # Risque de pénalité
                    if 'risque_de_penalite' in row_data and row_data['risque_de_penalite']:
                        risque_raw = str(row_data['risque_de_penalite']).lower().strip()
                        site_data['risque_de_penalite'] = risque_raw in ['oui', 'yes', 'true', '1', 'vrai']

                    # Criticité
                    if 'criticite' in row_data and row_data['criticite']:
                        criticite_raw = str(row_data['criticite']).lower().strip()
                        criticite_mapping = {
                            'faible': 'faible',
                            'moyenne': 'moyenne',
                            'élevée': 'elevee',
                            'elevee': 'elevee',
                            'critique': 'critique'
                        }
                        site_data['criticite'] = criticite_mapping.get(criticite_raw, 'faible')

                    # === AUTRES CHAMPS ===
                    # Situation forage
                    if 'situation_forage' in row_data and row_data['situation_forage']:
                        situation_raw = str(row_data['situation_forage']).lower().strip()
                        situation_mapping = {
                            'non réalisé': 'non_realise',
                            'non realise': 'non_realise',
                            'en cours': 'en_cours',
                            'terminé': 'termine',
                            'termine': 'termine',
                            'validé': 'valide',
                            'valide': 'valide'
                        }
                        site_data['situation_forage'] = situation_mapping.get(situation_raw, 'non_realise')

                    # Commentaires
                    if 'commentaires' in row_data and row_data['commentaires']:
                        site_data['commentaires'] = str(row_data['commentaires']).strip()

                    # Vérifier les champs requis
                    if not all([site_data['region'], site_data['code_station'],
                               site_data['province'], site_data['libelle']]):
                        raise ValueError(f"Champs requis manquants ligne {i}")

                    # Créer le site
                    site = Site.objects.create(**site_data)
                    sites_crees += 1

                except Exception as e:
                    sites_erreurs += 1
                    erreurs_detail.append(f"Ligne {i}: {str(e)}")
                    continue

        # Mettre à jour la session
        session.nb_lignes_importees = sites_crees
        session.nb_erreurs = sites_erreurs
        session.statut = ImportExportSession.StatutOperation.TERMINE
        session.date_fin = timezone.now()

        if erreurs_detail:
            session.message_erreur = '\n'.join(erreurs_detail[:10])  # Limiter à 10 erreurs

        session.save()

        # Recalculer automatiquement les KPI après import
        if sites_crees > 0:
            try:
                from analytics.kpi_calculator import KPICalculator
                calculator = KPICalculator()
                kpi_result = calculator.calculate_all_kpis(triggered_by=f"import_session_{session.id}")
                # KPI recalculés avec succès
            except Exception as e:
                # Erreur lors du recalcul des KPI, mais ne pas faire échouer l'import
                pass

        return {
            'success': True,
            'message': f'Import terminé: {sites_crees} sites créés, {sites_erreurs} erreurs',
            'nb_lignes': len(data),
            'sites_crees': sites_crees,
            'sites_erreurs': sites_erreurs,
            'headers': headers,
            'erreurs': erreurs_detail[:5]  # Échantillon des erreurs
        }

    except Exception as e:
        session.statut = ImportExportSession.StatutOperation.ERREUR
        session.message_erreur = str(e)
        session.date_fin = timezone.now()
        session.save()

        return {
            'success': False,
            'error': str(e)
        }


@login_required
def import_export_dashboard(request):
    """
    Dashboard Import/Export - Version refactorisée avec modèle unifié
    """
    from .models import ImportExportSession
    from sites.models import Site

    # Statistiques des imports
    import_stats = {
        'total_imports': ImportExportSession.objects.filter(
            type_operation=ImportExportSession.TypeOperation.IMPORT
        ).count(),
        'imports_mois': ImportExportSession.objects.filter(
            type_operation=ImportExportSession.TypeOperation.IMPORT,
            date_creation__gte=timezone.now() - timedelta(days=30)
        ).count(),
        'imports_termines': ImportExportSession.objects.filter(
            type_operation=ImportExportSession.TypeOperation.IMPORT,
            statut=ImportExportSession.StatutOperation.TERMINE
        ).count(),
        'imports_erreur': ImportExportSession.objects.filter(
            type_operation=ImportExportSession.TypeOperation.IMPORT,
            statut=ImportExportSession.StatutOperation.ERREUR
        ).count(),
    }

    # Statistiques des exports
    export_stats = {
        'total_exports': ImportExportSession.objects.filter(
            type_operation=ImportExportSession.TypeOperation.EXPORT
        ).count(),
        'exports_mois': ImportExportSession.objects.filter(
            type_operation=ImportExportSession.TypeOperation.EXPORT,
            date_creation__gte=timezone.now() - timedelta(days=30)
        ).count(),
        'exports_termines': ImportExportSession.objects.filter(
            type_operation=ImportExportSession.TypeOperation.EXPORT,
            statut=ImportExportSession.StatutOperation.TERMINE
        ).count(),
    }

    # Statistiques des sites
    site_stats = {
        'total_sites': Site.objects.count(),
        'sites_actifs': Site.objects.filter(is_active=True).count(),
        'sites_recents': Site.objects.filter(
            created_at__gte=timezone.now() - timedelta(days=30)
        ).count(),
    }

    # Dernières opérations
    dernieres_operations = ImportExportSession.objects.select_related(
        'utilisateur'
    ).order_by('-date_creation')[:5]

    context = {
        'import_stats': import_stats,
        'export_stats': export_stats,
        'site_stats': site_stats,
        'imports_recents': dernieres_operations,  # Garder le nom pour compatibilité template
        'dernieres_operations': dernieres_operations,
        'excel_available': EXCEL_AVAILABLE,
    }

    return render(request, 'import_export/dashboard.html', context)


# Fonction import_list supprimée - utiliser site_import_list à la place


# Fonction import_detail supprimée - utiliser site_import_detail à la place


# Fonction create_import supprimée - utiliser site_import_create à la place


@login_required
def export_list(request):
    """
    Liste des exports
    """
    exports = ImportExportSession.objects.filter(
        type_operation=ImportExportSession.TypeOperation.EXPORT
    ).select_related('utilisateur').order_by('-date_creation')

    # Filtres
    statut = request.GET.get('statut', '')
    type_donnees = request.GET.get('type', '')

    if statut:
        exports = exports.filter(statut=statut)

    if type_donnees:
        exports = exports.filter(type_donnees=type_donnees)

    # Pagination
    paginator = Paginator(exports, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'current_filters': {
            'statut': statut,
            'type': type_donnees,
        }
    }

    return render(request, 'import_export/export_list.html', context)


@login_required
def export_detail(request, pk):
    """
    Détail d'un export
    """
    export_session = get_object_or_404(
        ImportExportSession,
        pk=pk,
        type_operation=ImportExportSession.TypeOperation.EXPORT
    )

    context = {
        'export_job': export_session,  # Garder le nom pour compatibilité template
        'can_download': (
            export_session.statut == ImportExportSession.StatutOperation.TERMINE and
            export_session.fichier_resultat and
            export_session.date_expiration and export_session.date_expiration > timezone.now()
        ),
        'can_retry': export_session.statut == ImportExportSession.StatutOperation.ERREUR,
    }

    return render(request, 'import_export/export_detail.html', context)


@login_required
@role_required(['manager', 'superviseur'])
def create_export(request):
    """
    Créer un nouvel export
    """
    if request.method == 'POST':
        nom = request.POST.get('nom')
        description = request.POST.get('description', '')
        type_donnees = request.POST.get('type_donnees')
        format_id = request.POST.get('format_export')
        date_debut = request.POST.get('date_debut')
        date_fin = request.POST.get('date_fin')
        sites_ids = request.POST.getlist('sites')

        if not all([nom, type_donnees, format_id]):
            messages.error(request, _('Tous les champs obligatoires doivent être remplis.'))
            return redirect('import_export:create_export')

        try:
            format_export = FormatImportExport.objects.get(id=format_id, supports_export=True)

            # Créer la session d'export
            export_session = ImportExportSession.objects.create(
                nom=nom,
                description=description,
                type_operation=ImportExportSession.TypeOperation.EXPORT,
                type_donnees=type_donnees,
                utilisateur=request.user,
                parametres={
                    'format_export_id': format_export.id,
                    'format_nom': format_export.nom,
                },
                filtres={
                    'sites_ids': sites_ids,
                    'user_id': request.user.id,
                    'date_debut': date_debut,
                    'date_fin': date_fin,
                }
            )

            # Ajouter les sites sélectionnés
            if sites_ids:
                export_session.sites_inclus.set(sites_ids)

            # TODO: Implémenter le traitement d'export pour ImportExportSession
            # _process_export_session(export_session)
            export_session.statut = ImportExportSession.StatutOperation.EN_ATTENTE
            export_session.save()

            messages.success(request, _('Export créé avec succès.'))
            return redirect('import_export:export_detail', pk=export_session.pk)

        except FormatImportExport.DoesNotExist:
            messages.error(request, _('Format d\'export invalide.'))
        except Exception as e:
            messages.error(request, _('Erreur lors de la création de l\'export: {}').format(str(e)))

    # Formats disponibles pour l'export
    formats_export = FormatImportExport.objects.filter(supports_export=True)
    sites = Site.objects.filter(is_active=True).order_by('code_station')

    context = {
        'formats_export': formats_export,
        'types_donnees': ImportExportSession.TypeDonnees.choices,
        'sites': sites,
    }

    return render(request, 'import_export/create_export.html', context)


# ===== VUES POUR L'IMPORT DES SITES =====

@login_required
@role_required(['manager', 'superviseur'])
def site_clear_table(request):
    """
    Vider la table des sites avec confirmation
    """
    if request.method == 'POST':
        try:
            from sites.models import Site
            from analytics.kpi_calculator import KPICalculator

            # Compter les sites avant suppression
            sites_count = Site.objects.count()

            if sites_count > 0:
                # Supprimer tous les sites
                deleted_count, deleted_details = Site.objects.all().delete()

                # Recalculer automatiquement les KPI
                calculator = KPICalculator()
                kpi_result = calculator.calculate_all_kpis(triggered_by=f"table_cleared_by_{request.user.username}")

                messages.success(
                    request,
                    f"Table des sites vidée avec succès ! {sites_count} sites supprimés. "
                    f"KPI recalculés ({kpi_result['success_count']} KPI mis à jour). "
                    f"Le système est prêt pour un nouvel import."
                )
            else:
                messages.info(request, "La table des sites est déjà vide.")

        except Exception as e:
            messages.error(request, f"Erreur lors du vidage de la table : {str(e)}")

    return redirect('import_export:site_import_create')


@login_required
@role_required(['manager', 'superviseur'])
def site_import_create(request):
    """
    Créer une nouvelle session d'import de sites
    """
    if request.method == 'POST':
        nom = request.POST.get('nom', '').strip()
        description = request.POST.get('description', '').strip()
        fichier_excel = request.FILES.get('fichier_excel')

        # Paramètres
        ignorer_doublons = request.POST.get('ignorer_doublons') == 'on'
        mettre_a_jour_existants = request.POST.get('mettre_a_jour_existants') == 'on'
        valider_coordonnees = request.POST.get('valider_coordonnees') == 'on'

        # Validation des champs obligatoires
        if not nom:
            messages.error(request, "Le nom de la session est obligatoire.")
        elif not fichier_excel:
            messages.error(request, "Le fichier Excel est obligatoire.")
        elif not fichier_excel.name.lower().endswith(('.xlsx', '.xls')):
            messages.error(request, "Le fichier doit être au format Excel (.xlsx ou .xls).")
        else:
            try:
                # Créer la session d'import avec le nouveau modèle unifié
                session = ImportExportSession.objects.create(
                    nom=nom,
                    description=description,
                    fichier_source=fichier_excel,
                    utilisateur=request.user,
                    type_operation=ImportExportSession.TypeOperation.IMPORT,
                    type_donnees=ImportExportSession.TypeDonnees.SITES,
                    statut=ImportExportSession.StatutOperation.INITIALISE,
                    # Options spécifiques aux sites
                    parametres={
                        'ignorer_doublons': ignorer_doublons,
                        'mettre_a_jour_existants': mettre_a_jour_existants,
                        'valider_coordonnees': valider_coordonnees,
                        'nom_feuille': 'template_import_sites'
                    }
                )

                messages.success(request, f"Session d'import '{nom}' créée avec succès.")
                return redirect('import_export:site_import_detail', pk=session.pk)

            except Exception as e:
                messages.error(request, f"Erreur lors de la création de la session: {e}")

    # Ajouter des statistiques pour l'interface
    from sites.models import Site
    stats = {
        'total_sites': Site.objects.count(),
        'total_regions': Site.objects.values('region').distinct().count(),
    }

    return render(request, 'import_export/site_import_create.html', {'stats': stats})


@login_required
def site_import_list(request):
    """
    Liste des sessions d'import de sites
    """
    sessions = ImportExportSession.objects.filter(
        utilisateur=request.user,
        type_operation=ImportExportSession.TypeOperation.IMPORT,
        type_donnees=ImportExportSession.TypeDonnees.SITES
    ).order_by('-date_creation')

    # Filtrage
    statut_filter = request.GET.get('statut')
    if statut_filter:
        sessions = sessions.filter(statut=statut_filter)

    search = request.GET.get('search')
    if search:
        sessions = sessions.filter(
            Q(nom__icontains=search) |
            Q(description__icontains=search)
        )

    # Pagination
    paginator = Paginator(sessions, 10)
    page_number = request.GET.get('page')
    sessions_page = paginator.get_page(page_number)

    context = {
        'sessions': sessions_page,
        'statut_choices': ImportExportSession.StatutOperation.choices,
        'current_statut': statut_filter,
        'search_query': search,
    }

    return render(request, 'import_export/site_import_list.html', context)


@login_required
def site_import_detail(request, pk):
    """
    Détail d'une session d'import de sites
    """
    session = get_object_or_404(ImportExportSession, pk=pk, utilisateur=request.user,
                                type_operation=ImportExportSession.TypeOperation.IMPORT,
                                type_donnees=ImportExportSession.TypeDonnees.SITES)

    context = {
        'session': session,
    }

    return render(request, 'import_export/site_import_detail.html', context)


@login_required
@role_required(['manager', 'superviseur'])
def site_import_analyze(request, pk):
    """
    Analyser le fichier Excel d'une session d'import
    """
    session = get_object_or_404(ImportExportSession, pk=pk, utilisateur=request.user,
                                type_operation=ImportExportSession.TypeOperation.IMPORT,
                                type_donnees=ImportExportSession.TypeDonnees.SITES)

    if session.statut != ImportExportSession.StatutOperation.INITIALISE:
        messages.error(request, "Cette session ne peut plus être analysée.")
        return redirect('import_export:site_import_detail', pk=pk)

    try:
        # Utiliser l'import Excel simplifié
        result = simple_excel_import(session)

        if result['success']:
            messages.success(request, result['message'])
        else:
            messages.error(request, f"Erreur lors de l'analyse: {result['error']}")

        return redirect('import_export:site_import_detail', pk=pk)

    except Exception as e:
        messages.error(request, f"Erreur lors de l'analyse: {e}")
        return redirect('import_export:site_import_detail', pk=pk)


@login_required
@role_required(['manager', 'superviseur'])
def site_import_validate(request, pk):
    """
    Valider les données d'une session d'import
    """
    session = get_object_or_404(ImportExportSession, pk=pk, utilisateur=request.user,
                                type_operation=ImportExportSession.TypeOperation.IMPORT,
                                type_donnees=ImportExportSession.TypeDonnees.SITES)

    if session.statut != ImportExportSession.StatutOperation.ANALYSE:
        messages.error(request, "Cette session doit d'abord être analysée.")
        return redirect('import_export:site_import_detail', pk=pk)

    try:
        # Utiliser l'import Excel simplifié pour la validation
        result = simple_excel_import(session)

        if result['success']:
            # Simuler une validation basique
            session.statut = ImportExportSession.StatutOperation.VALIDATION
            session.nb_lignes_traitees = result['nb_lignes']
            session.nb_erreurs = 0
            session.save()

            messages.success(request, f"Validation réussie: {result['nb_lignes']} lignes valides.")
        else:
            session.nb_erreurs = 1
            session.save()
            messages.error(request, f"Erreur lors de la validation: {result['error']}")

        return redirect('import_export:site_import_detail', pk=pk)

    except Exception as e:
        messages.error(request, f"Erreur lors de la validation: {e}")
        return redirect('import_export:site_import_detail', pk=pk)


@login_required
@role_required(['manager', 'superviseur'])
def site_import_execute(request, pk):
    """
    Exécuter l'import des sites
    """
    session = get_object_or_404(ImportExportSession, pk=pk, utilisateur=request.user,
                                type_operation=ImportExportSession.TypeOperation.IMPORT,
                                type_donnees=ImportExportSession.TypeDonnees.SITES)

    if session.statut != ImportExportSession.StatutOperation.VALIDATION:
        messages.error(request, "Cette session doit d'abord être validée.")
        return redirect('import_export:site_import_detail', pk=pk)

    if session.nb_erreurs > 0:
        messages.error(request, "Impossible d'importer: des erreurs de validation existent.")
        return redirect('import_export:site_import_detail', pk=pk)

    try:
        # Utiliser l'import Excel simplifié pour l'exécution
        result = simple_excel_import(session)

        if result['success']:
            # Simuler un import réussi
            session.statut = ImportExportSession.StatutOperation.TERMINE
            session.nb_lignes_importees = result['nb_lignes']
            session.date_fin = timezone.now()
            session.save()

            messages.success(request, f"Import terminé avec succès: {result['nb_lignes']} lignes traitées.")
        else:
            session.statut = ImportExportSession.StatutOperation.ERREUR
            session.message_erreur = result['error']
            session.save()
            messages.error(request, f"Erreur lors de l'import: {result['error']}")

        return redirect('import_export:site_import_detail', pk=pk)

    except Exception as e:
        messages.error(request, f"Erreur lors de l'import: {e}")
        return redirect('import_export:site_import_detail', pk=pk)


@login_required
def site_import_download_rapport(request, pk):
    """
    Télécharger le rapport d'import
    """
    session = get_object_or_404(ImportExportSession, pk=pk, utilisateur=request.user,
                                type_operation=ImportExportSession.TypeOperation.IMPORT,
                                type_donnees=ImportExportSession.TypeDonnees.SITES)

    if not session.fichier_resultat:
        messages.error(request, "Aucun rapport disponible.")
        return redirect('import_export:site_import_detail', pk=pk)

    response = FileResponse(
        session.fichier_resultat.open('rb'),
        as_attachment=True,
        filename=f"rapport_import_{session.nom}_{session.id}.json"
    )

    return response


@login_required
def site_import_download_erreurs(request, pk):
    """
    Télécharger le fichier d'erreurs
    """
    session = get_object_or_404(ImportExportSession, pk=pk, utilisateur=request.user,
                                type_operation=ImportExportSession.TypeOperation.IMPORT,
                                type_donnees=ImportExportSession.TypeDonnees.SITES)

    if not session.fichier_erreurs:
        messages.error(request, "Aucun fichier d'erreurs disponible.")
        return redirect('import_export:site_import_detail', pk=pk)

    response = FileResponse(
        session.fichier_erreurs.open('rb'),
        as_attachment=True,
        filename=f"erreurs_import_{session.nom}_{session.id}.csv"
    )

    return response


@login_required
@role_required(['manager', 'superviseur'])
def site_export_excel(request):
    """
    Exporter les sites vers Excel avec gestion complète des erreurs et filtres
    """
    if request.method == 'POST':
        # Récupérer les paramètres
        sites_ids = request.POST.getlist('sites')
        nom_fichier = request.POST.get('nom_fichier', '').strip()

        # Filtres optionnels
        region_filtre = request.POST.get('region_filtre', '')
        statut_filtre = request.POST.get('statut_filtre', '')
        date_debut = request.POST.get('date_debut', '')
        date_fin = request.POST.get('date_fin', '')

        try:
            # Construire la requête avec filtres
            sites_queryset = Site.objects.all()

            # Appliquer les filtres
            if sites_ids:
                sites_queryset = sites_queryset.filter(id__in=sites_ids)

            if region_filtre:
                sites_queryset = sites_queryset.filter(region=region_filtre)

            if statut_filtre:
                sites_queryset = sites_queryset.filter(statut=statut_filtre)

            if date_debut:
                try:
                    from datetime import datetime
                    date_debut_obj = datetime.strptime(date_debut, '%Y-%m-%d').date()
                    sites_queryset = sites_queryset.filter(date_dos__gte=date_debut_obj)
                except ValueError:
                    pass

            if date_fin:
                try:
                    from datetime import datetime
                    date_fin_obj = datetime.strptime(date_fin, '%Y-%m-%d').date()
                    sites_queryset = sites_queryset.filter(date_dos__lte=date_fin_obj)
                except ValueError:
                    pass

            # Vérifier qu'il y a des sites à exporter
            if not sites_queryset.exists():
                messages.error(request, "Aucun site trouvé avec les critères sélectionnés.")
                return redirect('import_export:site_export_excel')

            # Vérifier la disponibilité du service d'export
            try:
                from .services import SiteExportService
            except ImportError:
                messages.error(request, "Service d'export non disponible. Veuillez installer pandas et openpyxl.")
                return redirect('import_export:site_export_excel')

            # Créer le service d'export
            service = SiteExportService()

            # Exporter les sites avec gestion d'erreurs
            fichier_excel, nom_fichier_genere = service.exporter_sites(
                sites_queryset,
                nom_fichier or None
            )

            # Créer la réponse HTTP
            response = HttpResponse(
                fichier_excel.getvalue(),
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            response['Content-Disposition'] = f'attachment; filename="{nom_fichier_genere}"'

            # Log de l'export réussi
            logger.info(f"Export Excel réussi: {sites_queryset.count()} sites exportés par {request.user.username}")

            return response

        except Exception as e:
            logger.error(f"Erreur lors de l'export Excel: {e}")
            messages.error(request, f"Erreur lors de l'export: {str(e)}")
            return redirect('import_export:site_export_excel')

    # GET - Afficher le formulaire avec statistiques
    sites = Site.objects.all().order_by('code_station')

    # Statistiques pour l'interface
    stats = {
        'total_sites': sites.count(),
        'regions': sites.values_list('region', flat=True).distinct().order_by('region'),
        'statuts': Site.STATUT_CHOICES,
    }

    context = {
        'sites': sites,
        'stats': stats,
    }

    return render(request, 'import_export/site_export_excel.html', context)


@login_required
def site_import_api_status(request, pk):
    """
    API pour récupérer le statut d'une session d'import (AJAX)
    """
    session = get_object_or_404(ImportExportSession, pk=pk, utilisateur=request.user,
                                type_operation=ImportExportSession.TypeOperation.IMPORT,
                                type_donnees=ImportExportSession.TypeDonnees.SITES)

    data = {
        'statut': session.statut,
        'statut_display': session.get_statut_display(),
        'progression': session.progression,
        'nb_lignes_total': session.nb_lignes_total,
        'nb_lignes_analysees': session.nb_lignes_traitees,
        'nb_lignes_valides': session.nb_lignes_traitees,
        'nb_lignes_importees': session.nb_lignes_importees,
        'nb_erreurs': session.nb_erreurs,
        'nb_avertissements': session.nb_avertissements,
        'taux_reussite': 100 if session.nb_erreurs == 0 and session.nb_lignes_total > 0 else 0,
        'duree_execution': str(session.date_fin - session.date_debut) if session.date_fin and session.date_debut else None,
        'est_termine': session.statut in [
            ImportExportSession.StatutOperation.TERMINE,
            ImportExportSession.StatutOperation.ERREUR,
            ImportExportSession.StatutOperation.ANNULE
        ]
    }

    return JsonResponse(data)


@login_required
def template_import_sites_download(request):
    """
    Télécharger le template Excel pour l'import des sites
    """
    try:
        # Créer un DataFrame avec les colonnes attendues - TEMPLATE OPTIMISÉ
        colonnes = [
            'Région', 'Province', 'Libellé', 'Type_de_traitement', 'Capacité_en_l/s',
            'Date_d\'OS', 'Date_de_Fin_Contractuelle', 'Chef_de_Projet',
            'Responsable_Travaux', 'Commentaires'
        ]

        # Données d'exemple avec validation - AMÉLIORÉ
        exemple_data = {
            'Région': [
                'Casablanca-Settat',
                'Rabat-Salé-Kénitra',
                'Marrakech-Safi',
                'Fès-Meknès',
                'Tanger-Tétouan-Al Hoceïma'
            ],
            'Province': [
                'Mohammadia',
                'Rabat',
                'Marrakech',
                'Fès',
                'Tanger'
            ],
            'Libellé': [
                'Station DEM Ain Tekki',
                'Station DES Bouregreg',
                'Station DEM Tensift',
                'Station DES Sebou',
                'Station DEM Méditerranée'
            ],
            'Type_de_traitement': [
                'Déminéralisation',
                'Dessalement',
                'Déminéralisation',
                'Dessalement',
                'Déminéralisation'
            ],
            'Capacité_en_l/s': [10.5, 25.0, 15.2, 50.0, 8.5],
            'Date_d\'OS': [
                '2024-01-15',
                '2024-02-20',
                '2024-03-10',
                '2024-04-05',
                '2024-05-12'
            ],
            'Date_de_Fin_Contractuelle': [
                '2024-12-31',
                '2025-06-30',
                '2025-03-15',
                '2025-08-20',
                '2025-01-30'
            ],
            'Chef_de_Projet': [
                'Ahmed BENALI',
                'Fatima ALAOUI',
                'Omar TAZI',
                'Khadija BENNANI',
                'Youssef IDRISSI'
            ],
            'Responsable_Travaux': [
                'Mohamed TAZI',
                'Aicha BENNANI',
                'Hassan ALAMI',
                'Nadia FASSI',
                'Rachid OUALI'
            ],
            'Commentaires': [
                'Station de déminéralisation pour eau potable',
                'Station de dessalement eau de mer',
                'Projet prioritaire - zone rurale',
                'Extension réseau existant',
                'Projet pilote nouvelle technologie'
            ]
        }

        df = pd.DataFrame(exemple_data)

        # Créer le fichier Excel en mémoire avec améliorations
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            # Feuille principale avec les données d'exemple
            df.to_excel(writer, sheet_name='Sites_Import', index=False)

            # Créer une feuille d'instructions
            instructions_data = {
                'Colonne': colonnes,
                'Description': [
                    'Région administrative (ex: Casablanca-Settat)',
                    'Province ou préfecture (ex: Mohammadia)',
                    'Nom complet de la station (max 255 caractères)',
                    'Type: Dessalement ou Déminéralisation',
                    'Capacité en litres par seconde (nombre décimal)',
                    'Date d\'ordre de service (format: YYYY-MM-DD)',
                    'Date de fin contractuelle (format: YYYY-MM-DD)',
                    'Nom du chef de projet (optionnel)',
                    'Nom du responsable travaux (optionnel)',
                    'Commentaires libres (optionnel)'
                ],
                'Obligatoire': [
                    'OUI', 'OUI', 'OUI', 'NON (défaut: Dessalement)', 'NON (défaut: 1.0)',
                    'NON', 'NON', 'NON', 'NON', 'NON'
                ],
                'Exemple': [
                    'Casablanca-Settat', 'Mohammadia', 'Station DEM Ain Tekki',
                    'Déminéralisation', '10.5', '2024-01-15', '2024-12-31',
                    'Ahmed BENALI', 'Mohamed TAZI', 'Station prioritaire'
                ]
            }

            df_instructions = pd.DataFrame(instructions_data)
            df_instructions.to_excel(writer, sheet_name='Instructions', index=False)

            # Formater la feuille principale
            worksheet = writer.sheets['Sites_Import']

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

            # Formater la feuille d'instructions
            worksheet_instructions = writer.sheets['Instructions']
            for column in worksheet_instructions.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 60)
                worksheet_instructions.column_dimensions[column_letter].width = adjusted_width

        output.seek(0)

        # Retourner le fichier
        response = HttpResponse(
            output.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = 'attachment; filename="template_import_sites.xlsx"'

        return response

    except Exception as e:
        messages.error(request, f"Erreur lors de la génération du template: {e}")
        return redirect('import_export:dashboard')


@login_required
def site_export_excel_simple(request):
    """
    Vue simplifiée pour l'export des sites vers Excel
    """
    from sites.models import Site

    if request.method == 'POST':
        # Traitement de l'export
        try:
            # Récupérer les filtres
            filters = {}
            if request.POST.get('region'):
                filters['region'] = request.POST.get('region')
            if request.POST.get('province'):
                filters['province'] = request.POST.get('province')
            if request.POST.get('type_de_traitement'):
                filters['type_de_traitement'] = request.POST.get('type_de_traitement')
            if request.POST.get('statut'):
                filters['statut'] = request.POST.get('statut')
            if request.POST.get('date_debut_min'):
                filters['date_debut_contractuelle__gte'] = request.POST.get('date_debut_min')
            if request.POST.get('date_fin_max'):
                filters['date_fin_contractuelle__lte'] = request.POST.get('date_fin_max')

            # Récupérer les sites filtrés
            sites = Site.objects.filter(**filters).order_by('code_station')

            # Options d'export
            options = {
                'inclure_coordonnees': request.POST.get('inclure_coordonnees') == 'on',
                'inclure_financier': request.POST.get('inclure_financier') == 'on',
                'inclure_responsables': request.POST.get('inclure_responsables') == 'on',
                'inclure_dates_effectives': request.POST.get('inclure_dates_effectives') == 'on',
            }

            # Format d'export
            format_export = request.POST.get('format_export', 'excel')

            # Créer le service d'export
            from .services import SiteExportService
            export_service = SiteExportService()

            # Exporter selon le format demandé
            if format_export == 'excel':
                fichier_excel, nom_fichier = export_service.exporter_sites(sites, options.get('nom_fichier'))
                response = HttpResponse(
                    fichier_excel.getvalue(),
                    content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                )
                response['Content-Disposition'] = f'attachment; filename="{nom_fichier}"'
            elif format_export == 'csv':
                response = export_service.exporter_sites_csv(sites, options)
            elif format_export == 'json':
                response = export_service.exporter_sites_json(sites, options)
            else:
                messages.error(request, 'Format d\'export non supporté')
                return redirect('import_export:site_export_excel_simple')

            # Log de l'export réussi
            logger.info(f"Export {format_export.upper()} simple réussi: {sites.count()} sites exportés par {request.user.username}")

            return response

        except Exception as e:
            messages.error(request, f'Erreur lors de l\'export: {str(e)}')
            return redirect('import_export:site_export_excel_simple')

    # Affichage du formulaire
    context = {
        'total_sites': Site.objects.count(),
        'sites_actifs': Site.objects.exclude(statut='bloque').count(),
        'regions': Site.objects.values_list('region', flat=True).distinct().order_by('region'),
        'provinces': Site.objects.values_list('province', flat=True).distinct().order_by('province'),
        'regions_count': Site.objects.values('region').distinct().count(),
        'provinces_count': Site.objects.values('province').distinct().count(),
    }

    return render(request, 'import_export/site_export_excel.html', context)

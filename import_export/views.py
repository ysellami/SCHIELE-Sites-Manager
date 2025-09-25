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
import csv
import io
from datetime import timedelta
from decimal import Decimal

# Imports pour traitement des fichiers Excel
try:
    import openpyxl
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    from openpyxl.utils import get_column_letter
    EXCEL_AVAILABLE = True
except ImportError:
    EXCEL_AVAILABLE = False

# Imports pour pandas
try:
    import pandas as pd
    PANDAS_AVAILABLE = True
    from .services import SiteImportService
except ImportError:
    PANDAS_AVAILABLE = False
    from .services_simple import SimpleImportService as SiteImportService

from .models import FormatImportExport, ImportJob, ExportJob, SiteImportSession
from sites.models import Site
from tasks.models import Task
from finance.models import Facture
from users.decorators import role_required


@login_required
def import_export_dashboard(request):
    """
    Dashboard Import/Export
    """
    # Statistiques des imports
    import_stats = {
        'total_imports': ImportJob.objects.count(),
        'imports_mois': ImportJob.objects.filter(
            date_creation__gte=timezone.now() - timedelta(days=30)
        ).count(),
        'imports_termines': ImportJob.objects.filter(
            statut=ImportJob.StatutImport.TERMINE
        ).count(),
        'imports_erreur': ImportJob.objects.filter(
            statut=ImportJob.StatutImport.ERREUR
        ).count(),
    }

    # Statistiques des exports
    export_stats = {
        'total_exports': ExportJob.objects.count(),
        'exports_mois': ExportJob.objects.filter(
            date_creation__gte=timezone.now() - timedelta(days=30)
        ).count(),
        'exports_termines': ExportJob.objects.filter(
            statut=ExportJob.StatutExport.TERMINE
        ).count(),
        'exports_erreur': ExportJob.objects.filter(
            statut=ExportJob.StatutExport.ERREUR
        ).count(),
    }

    # Formats disponibles
    formats_import = FormatImportExport.objects.filter(supports_import=True)
    formats_export = FormatImportExport.objects.filter(supports_export=True)

    # Jobs récents
    imports_recents = ImportJob.objects.select_related('created_by').order_by('-date_creation')[:5]
    exports_recents = ExportJob.objects.select_related('created_by').order_by('-date_creation')[:5]

    context = {
        'import_stats': import_stats,
        'export_stats': export_stats,
        'formats_import': formats_import,
        'formats_export': formats_export,
        'imports_recents': imports_recents,
        'exports_recents': exports_recents,
        'excel_available': EXCEL_AVAILABLE,
    }

    return render(request, 'import_export/dashboard.html', context)


@login_required
def import_list(request):
    """
    Liste des imports
    """
    imports = ImportJob.objects.select_related(
        'format_import', 'created_by'
    ).order_by('-date_creation')

    # Filtres
    statut = request.GET.get('statut', '')
    type_donnees = request.GET.get('type', '')

    if statut:
        imports = imports.filter(statut=statut)

    if type_donnees:
        imports = imports.filter(type_donnees=type_donnees)

    # Pagination
    paginator = Paginator(imports, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'current_filters': {
            'statut': statut,
            'type': type_donnees,
        }
    }

    return render(request, 'import_export/import_list.html', context)


@login_required
def import_detail(request, pk):
    """
    Détail d'un import
    """
    import_job = get_object_or_404(ImportJob, pk=pk)

    context = {
        'import_job': import_job,
        'can_retry': import_job.statut == ImportJob.StatutImport.ERREUR,
        'can_download_errors': import_job.fichier_erreurs and import_job.fichier_erreurs.name,
    }

    return render(request, 'import_export/import_detail.html', context)


@login_required
@role_required(['manager', 'superviseur'])
def create_import(request):
    """
    Créer un nouvel import
    """
    if request.method == 'POST':
        nom = request.POST.get('nom')
        description = request.POST.get('description', '')
        type_donnees = request.POST.get('type_donnees')
        format_id = request.POST.get('format_import')
        fichier = request.FILES.get('fichier_source')

        if not all([nom, type_donnees, format_id, fichier]):
            messages.error(request, _('Tous les champs obligatoires doivent être remplis.'))
            return redirect('import_export:create_import')

        try:
            format_import = FormatImportExport.objects.get(id=format_id, supports_import=True)

            # Créer l'import job
            import_job = ImportJob.objects.create(
                nom=nom,
                description=description,
                type_donnees=type_donnees,
                format_import=format_import,
                fichier_source=fichier,
                created_by=request.user
            )

            # Traiter l'import en arrière-plan (ici on le fait directement)
            _process_import(import_job)

            messages.success(request, _('Import créé avec succès.'))
            return redirect('import_export:import_detail', pk=import_job.pk)

        except FormatImportExport.DoesNotExist:
            messages.error(request, _('Format d\'import invalide.'))
        except Exception as e:
            messages.error(request, _('Erreur lors de la création de l\'import: {}').format(str(e)))

    # Formats disponibles pour l'import
    formats_import = FormatImportExport.objects.filter(supports_import=True)

    context = {
        'formats_import': formats_import,
        'types_donnees': ImportJob.TypeDonnees.choices,
    }

    return render(request, 'import_export/create_import.html', context)


@login_required
def export_list(request):
    """
    Liste des exports
    """
    exports = ExportJob.objects.select_related(
        'format_export', 'created_by'
    ).order_by('-date_creation')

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
    export_job = get_object_or_404(ExportJob, pk=pk)

    context = {
        'export_job': export_job,
        'can_download': (
            export_job.statut == ExportJob.StatutExport.TERMINE and
            export_job.fichier_resultat and
            not export_job.is_expired
        ),
        'can_retry': export_job.statut == ExportJob.StatutExport.ERREUR,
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

            # Créer l'export job
            export_job = ExportJob.objects.create(
                nom=nom,
                description=description,
                type_donnees=type_donnees,
                format_export=format_export,
                date_debut=date_debut if date_debut else None,
                date_fin=date_fin if date_fin else None,
                created_by=request.user,
                filtres={
                    'sites_ids': sites_ids,
                    'user_id': request.user.id,
                }
            )

            # Ajouter les sites sélectionnés
            if sites_ids:
                export_job.sites_inclus.set(sites_ids)

            # Traiter l'export en arrière-plan
            _process_export(export_job)

            messages.success(request, _('Export créé avec succès.'))
            return redirect('import_export:export_detail', pk=export_job.pk)

        except FormatImportExport.DoesNotExist:
            messages.error(request, _('Format d\'export invalide.'))
        except Exception as e:
            messages.error(request, _('Erreur lors de la création de l\'export: {}').format(str(e)))

    # Formats disponibles pour l'export
    formats_export = FormatImportExport.objects.filter(supports_export=True)
    sites = Site.objects.filter(is_active=True).order_by('code_station')

    context = {
        'formats_export': formats_export,
        'types_donnees': ExportJob.TypeDonnees.choices,
        'sites': sites,
    }

    return render(request, 'import_export/create_export.html', context)


def _process_import(import_job):
    """
    Traite un job d'import
    """
    try:
        import_job.statut = ImportJob.StatutImport.EN_COURS
        import_job.date_debut = timezone.now()
        import_job.save()

        # Traitement selon le type de format
        if import_job.format_import.type_format == FormatImportExport.TypeFormat.EXCEL:
            _process_excel_import(import_job)
        elif import_job.format_import.type_format == FormatImportExport.TypeFormat.CSV:
            _process_csv_import(import_job)
        elif import_job.format_import.type_format == FormatImportExport.TypeFormat.JSON:
            _process_json_import(import_job)
        else:
            raise Exception(f"Format non supporté: {import_job.format_import.type_format}")

        import_job.statut = ImportJob.StatutImport.TERMINE
        import_job.date_fin = timezone.now()
        import_job.save()

    except Exception as e:
        import_job.statut = ImportJob.StatutImport.ERREUR
        import_job.message_erreur = str(e)
        import_job.date_fin = timezone.now()
        import_job.save()


def _process_excel_import(import_job):
    """
    Traite un import Excel
    """
    if not EXCEL_AVAILABLE:
        raise Exception("openpyxl n'est pas installé")

    # Ouvrir le fichier Excel
    wb = openpyxl.load_workbook(import_job.fichier_source.path)
    ws = wb.active

    # Lire les données
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        raise Exception("Le fichier Excel est vide")

    # La première ligne contient les en-têtes
    headers = rows[0]
    data_rows = rows[1:]

    import_job.nombre_lignes_total = len(data_rows)
    import_job.save()

    # Traiter selon le type de données
    if import_job.type_donnees == ImportJob.TypeDonnees.SITES:
        _import_sites_from_rows(import_job, headers, data_rows)
    elif import_job.type_donnees == ImportJob.TypeDonnees.TASKS:
        _import_tasks_from_rows(import_job, headers, data_rows)
    else:
        raise Exception(f"Type de données non supporté: {import_job.type_donnees}")


def _process_csv_import(import_job):
    """
    Traite un import CSV
    """
    with open(import_job.fichier_source.path, 'r', encoding='utf-8') as csvfile:
        # Détecter le délimiteur
        sample = csvfile.read(1024)
        csvfile.seek(0)
        sniffer = csv.Sniffer()
        delimiter = sniffer.sniff(sample).delimiter

        reader = csv.reader(csvfile, delimiter=delimiter)
        rows = list(reader)

        if not rows:
            raise Exception("Le fichier CSV est vide")

        headers = rows[0]
        data_rows = rows[1:]

        import_job.nombre_lignes_total = len(data_rows)
        import_job.save()

        # Traiter selon le type de données
        if import_job.type_donnees == ImportJob.TypeDonnees.SITES:
            _import_sites_from_rows(import_job, headers, data_rows)
        elif import_job.type_donnees == ImportJob.TypeDonnees.TASKS:
            _import_tasks_from_rows(import_job, headers, data_rows)
        else:
            raise Exception(f"Type de données non supporté: {import_job.type_donnees}")


def _import_sites_from_rows(import_job, headers, data_rows):
    """
    Importe des sites depuis des lignes de données
    """
    # Mapping des colonnes (exemple simplifié)
    column_mapping = {
        'code_station': ['code', 'code_site', 'code_station', 'site_code'],
        'libelle': ['libelle', 'nom', 'name', 'titre'],
        'region': ['region', 'région'],
        'province': ['province', 'ville', 'city'],
        'budget_previsionnel': ['budget', 'budget_previsionnel', 'montant'],
    }

    # Trouver les indices des colonnes
    column_indices = {}
    for field, possible_names in column_mapping.items():
        for i, header in enumerate(headers):
            if header.lower().strip() in [name.lower() for name in possible_names]:
                column_indices[field] = i
                break

    imported_count = 0
    error_count = 0
    errors = []

    for row_num, row in enumerate(data_rows, start=2):  # Start at 2 because row 1 is headers
        try:
            # Extraire les données de la ligne
            site_data = {}
            for field, col_index in column_indices.items():
                if col_index < len(row) and row[col_index] is not None:
                    value = str(row[col_index]).strip()
                    if value:
                        site_data[field] = value

            # Validation minimale
            if 'code_station' not in site_data:
                raise ValueError("Code station manquant")

            # Créer ou mettre à jour le site
            site, created = Site.objects.get_or_create(
                code_station=site_data['code_station'],
                defaults={
                    'libelle': site_data.get('libelle', ''),
                    'region': site_data.get('region', ''),
                    'province': site_data.get('province', ''),
                    'budget_previsionnel': Decimal(site_data.get('budget_previsionnel', '0') or '0'),
                    'is_active': True,
                }
            )

            if not created:
                # Mettre à jour les champs si le site existe déjà
                for field, value in site_data.items():
                    if field != 'code_station' and hasattr(site, field):
                        if field == 'budget_previsionnel':
                            setattr(site, field, Decimal(value or '0'))
                        else:
                            setattr(site, field, value)
                site.save()

            imported_count += 1

        except Exception as e:
            error_count += 1
            errors.append({
                'row': row_num,
                'error': str(e),
                'data': row
            })

    # Mettre à jour les statistiques
    import_job.nombre_lignes_importees = imported_count
    import_job.nombre_erreurs = error_count
    import_job.log_import = f"Importé: {imported_count}, Erreurs: {error_count}"

    # Créer un fichier d'erreurs si nécessaire
    if errors:
        _create_error_file(import_job, errors)

    import_job.save()


def _import_tasks_from_rows(import_job, headers, data_rows):
    """
    Importe des tâches depuis des lignes de données
    """
    # Implémentation similaire pour les tâches
    # Pour l'instant, on simule
    import_job.nombre_lignes_importees = len(data_rows)
    import_job.nombre_erreurs = 0
    import_job.log_import = f"Simulation: {len(data_rows)} tâches traitées"
    import_job.save()


def _create_error_file(import_job, errors):
    """
    Crée un fichier d'erreurs pour l'import
    """
    # Créer un fichier CSV avec les erreurs
    output = io.StringIO()
    writer = csv.writer(output)

    # En-tête
    writer.writerow(['Ligne', 'Erreur', 'Données'])

    # Erreurs
    for error in errors:
        writer.writerow([error['row'], error['error'], str(error['data'])])

    # Sauvegarder le fichier
    filename = f"errors_{import_job.id}_{timezone.now().strftime('%Y%m%d_%H%M%S')}.csv"
    filepath = os.path.join(settings.MEDIA_ROOT, 'imports', 'errors', filename)

    # Créer le répertoire s'il n'existe pas
    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    with open(filepath, 'w', encoding='utf-8', newline='') as f:
        f.write(output.getvalue())

    import_job.fichier_erreurs.name = f'imports/errors/{filename}'
    import_job.save()


def _process_json_import(import_job):
    """
    Traite un import JSON
    """
    try:
        import json

        # Lire le fichier JSON
        with open(import_job.fichier.path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # Traitement selon le type de données
        if import_job.type_donnees == ImportJob.TypeDonnees.SITES:
            _process_json_sites_import(import_job, data)
        else:
            raise Exception(f"Type de données non supporté pour JSON: {import_job.type_donnees}")

    except Exception as e:
        import_job.statut = ImportJob.StatutImport.ERREUR
        import_job.message_erreur = str(e)
        import_job.save()
        raise


def _process_json_sites_import(import_job, data):
    """
    Traite un import JSON de sites
    """
    from sites.models import Site

    sites_crees = 0
    sites_mis_a_jour = 0
    erreurs = []

    # Traiter chaque site dans les données JSON
    for item in data:
        try:
            # Créer ou mettre à jour le site
            site_data = {
                'libelle': item.get('libelle', ''),
                'region': item.get('region', ''),
                'province': item.get('province', ''),
                'type_de_traitement': item.get('type_de_traitement', 'dessalement'),
                'capacite_en_lps': item.get('capacite_en_lps', 0),
                'chef_de_projet': item.get('chef_de_projet', ''),
                'responsable_travaux': item.get('responsable_travaux', ''),
                'commentaires': item.get('commentaires', ''),
            }

            # Générer un code station si pas fourni
            if not item.get('code_station'):
                site_data['code_station'] = f"{site_data['region'][:2].upper()}-{site_data['province'][:3].upper()}-{sites_crees + 1:03d}"
            else:
                site_data['code_station'] = item['code_station']

            site, created = Site.objects.get_or_create(
                code_station=site_data['code_station'],
                defaults=site_data
            )

            if created:
                sites_crees += 1
            else:
                # Mettre à jour les champs
                for key, value in site_data.items():
                    setattr(site, key, value)
                site.save()
                sites_mis_a_jour += 1

        except Exception as e:
            erreurs.append(f"Erreur pour l'item {item}: {str(e)}")

    # Mettre à jour les statistiques
    import_job.nb_lignes_traitees = len(data)
    import_job.nb_lignes_importees = sites_crees + sites_mis_a_jour
    import_job.nb_erreurs = len(erreurs)

    if erreurs:
        import_job.message_erreur = '\n'.join(erreurs[:10])  # Limiter à 10 erreurs


def _process_export(export_job):
    """
    Traite un job d'export
    """
    try:
        export_job.statut = ExportJob.StatutExport.EN_COURS
        export_job.date_debut_traitement = timezone.now()
        export_job.save()

        # Traitement selon le type de format
        if export_job.format_export.type_format == FormatImportExport.TypeFormat.EXCEL:
            _process_excel_export(export_job)
        elif export_job.format_export.type_format == FormatImportExport.TypeFormat.CSV:
            _process_csv_export(export_job)
        elif export_job.format_export.type_format == FormatImportExport.TypeFormat.KML:
            _process_kml_export(export_job)
        elif export_job.format_export.type_format == FormatImportExport.TypeFormat.JSON:
            _process_json_export(export_job)
        else:
            raise Exception(f"Format non supporté: {export_job.format_export.type_format}")

        export_job.statut = ExportJob.StatutExport.TERMINE
        export_job.date_fin_traitement = timezone.now()
        # Définir une date d'expiration (30 jours)
        export_job.date_expiration = timezone.now() + timedelta(days=30)
        export_job.save()

    except Exception as e:
        export_job.statut = ExportJob.StatutExport.ERREUR
        export_job.message_erreur = str(e)
        export_job.date_fin_traitement = timezone.now()
        export_job.save()


def _process_excel_export(export_job):
    """
    Traite un export Excel
    """
    if not EXCEL_AVAILABLE:
        raise Exception("openpyxl n'est pas installé")

    # Récupérer les données selon le type
    if export_job.type_donnees == ExportJob.TypeDonnees.SITES:
        data = _get_sites_data(export_job)
        headers = ['Code Station', 'Libellé', 'Région', 'Province', 'Statut', 'Avancement (%)', 'Budget (MAD)', 'Montant Facturé (MAD)']
    elif export_job.type_donnees == ExportJob.TypeDonnees.TASKS:
        data = _get_tasks_data(export_job)
        headers = ['Titre', 'Site', 'Statut', 'Priorité', 'Date Début', 'Date Échéance', 'Assigné à']
    elif export_job.type_donnees == ExportJob.TypeDonnees.FACTURES:
        data = _get_factures_data(export_job)
        headers = ['Numéro', 'Site', 'Type', 'Montant HT', 'Montant TTC', 'Date Émission', 'Statut']
    else:
        raise Exception(f"Type de données non supporté: {export_job.type_donnees}")

    # Créer le workbook Excel
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Export"

    # Styles
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    # En-têtes
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.border = border

    # Données
    for row_num, row_data in enumerate(data, 2):
        for col, value in enumerate(row_data, 1):
            cell = ws.cell(row=row_num, column=col, value=value)
            cell.border = border

    # Ajuster la largeur des colonnes
    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width

    # Sauvegarder le fichier
    filename = f"export_{export_job.id}_{timezone.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    filepath = os.path.join(settings.MEDIA_ROOT, 'exports', filename)

    # Créer le répertoire s'il n'existe pas
    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    wb.save(filepath)

    # Mettre à jour l'export job
    export_job.fichier_resultat.name = f'exports/{filename}'
    export_job.taille_fichier = os.path.getsize(filepath)
    export_job.nombre_enregistrements = len(data)
    export_job.save()


def _process_csv_export(export_job):
    """
    Traite un export CSV
    """
    # Récupérer les données selon le type
    if export_job.type_donnees == ExportJob.TypeDonnees.SITES:
        data = _get_sites_data(export_job)
        headers = ['Code Station', 'Libellé', 'Région', 'Province', 'Statut', 'Avancement (%)', 'Budget (MAD)', 'Montant Facturé (MAD)']
    elif export_job.type_donnees == ExportJob.TypeDonnees.TASKS:
        data = _get_tasks_data(export_job)
        headers = ['Titre', 'Site', 'Statut', 'Priorité', 'Date Début', 'Date Échéance', 'Assigné à']
    elif export_job.type_donnees == ExportJob.TypeDonnees.FACTURES:
        data = _get_factures_data(export_job)
        headers = ['Numéro', 'Site', 'Type', 'Montant HT', 'Montant TTC', 'Date Émission', 'Statut']
    else:
        raise Exception(f"Type de données non supporté: {export_job.type_donnees}")

    # Créer le fichier CSV
    filename = f"export_{export_job.id}_{timezone.now().strftime('%Y%m%d_%H%M%S')}.csv"
    filepath = os.path.join(settings.MEDIA_ROOT, 'exports', filename)

    # Créer le répertoire s'il n'existe pas
    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    with open(filepath, 'w', encoding='utf-8', newline='') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(headers)
        writer.writerows(data)

    # Mettre à jour l'export job
    export_job.fichier_resultat.name = f'exports/{filename}'
    export_job.taille_fichier = os.path.getsize(filepath)
    export_job.nombre_enregistrements = len(data)
    export_job.save()


def _process_kml_export(export_job):
    """
    Traite un export KML (pour les sites avec coordonnées GPS)
    """
    if export_job.type_donnees != ExportJob.TypeDonnees.SITES:
        raise Exception("L'export KML n'est disponible que pour les sites")

    # Récupérer les sites avec coordonnées
    sites_query = Site.objects.filter(is_active=True)

    # Appliquer les filtres
    if export_job.sites_inclus.exists():
        sites_query = sites_query.filter(id__in=export_job.sites_inclus.values_list('id', flat=True))

    if export_job.date_debut:
        sites_query = sites_query.filter(date_creation__gte=export_job.date_debut)

    if export_job.date_fin:
        sites_query = sites_query.filter(date_creation__lte=export_job.date_fin)

    sites = sites_query.exclude(latitude__isnull=True, longitude__isnull=True)

    # Générer le KML
    kml_content = _generate_kml_content(sites)

    # Sauvegarder le fichier
    filename = f"export_{export_job.id}_{timezone.now().strftime('%Y%m%d_%H%M%S')}.kml"
    filepath = os.path.join(settings.MEDIA_ROOT, 'exports', filename)

    # Créer le répertoire s'il n'existe pas
    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(kml_content)

    # Mettre à jour l'export job
    export_job.fichier_resultat.name = f'exports/{filename}'
    export_job.taille_fichier = os.path.getsize(filepath)
    export_job.nombre_enregistrements = sites.count()
    export_job.save()


def _get_sites_data(export_job):
    """
    Récupère les données des sites pour l'export
    """
    sites_query = Site.objects.filter(is_active=True)

    # Appliquer les filtres
    if export_job.sites_inclus.exists():
        sites_query = sites_query.filter(id__in=export_job.sites_inclus.values_list('id', flat=True))

    if export_job.date_debut:
        sites_query = sites_query.filter(date_creation__gte=export_job.date_debut)

    if export_job.date_fin:
        sites_query = sites_query.filter(date_creation__lte=export_job.date_fin)

    sites = sites_query.order_by('code_station')

    data = []
    for site in sites:
        data.append([
            site.code_station,
            site.libelle,
            site.region or '',
            site.province or '',
            site.get_statut_display() if hasattr(site, 'get_statut_display') else '',
            site.avancement or 0,
            float(site.budget_previsionnel or 0),
            float(site.montant_facture or 0),
        ])

    return data


def _get_tasks_data(export_job):
    """
    Récupère les données des tâches pour l'export
    """
    tasks_query = Task.objects.all()

    # Appliquer les filtres
    if export_job.sites_inclus.exists():
        tasks_query = tasks_query.filter(site__in=export_job.sites_inclus.all())

    if export_job.date_debut:
        tasks_query = tasks_query.filter(date_creation__gte=export_job.date_debut)

    if export_job.date_fin:
        tasks_query = tasks_query.filter(date_creation__lte=export_job.date_fin)

    tasks = tasks_query.select_related('site', 'assigned_to').order_by('date_creation')

    data = []
    for task in tasks:
        data.append([
            task.titre,
            task.site.code_station if task.site else '',
            task.get_statut_display() if hasattr(task, 'get_statut_display') else task.statut,
            task.get_priorite_display() if hasattr(task, 'get_priorite_display') else task.priorite,
            task.date_debut.strftime('%d/%m/%Y') if task.date_debut else '',
            task.date_echeance.strftime('%d/%m/%Y') if task.date_echeance else '',
            task.assigned_to.get_full_name() if task.assigned_to else '',
        ])

    return data


def _get_factures_data(export_job):
    """
    Récupère les données des factures pour l'export
    """
    factures_query = Facture.objects.all()

    # Appliquer les filtres
    if export_job.sites_inclus.exists():
        factures_query = factures_query.filter(site__in=export_job.sites_inclus.all())

    if export_job.date_debut:
        factures_query = factures_query.filter(date_emission__gte=export_job.date_debut)

    if export_job.date_fin:
        factures_query = factures_query.filter(date_emission__lte=export_job.date_fin)

    factures = factures_query.select_related('site').order_by('date_emission')

    data = []
    for facture in factures:
        data.append([
            facture.numero,
            facture.site.code_station if facture.site else '',
            facture.get_type_facture_display() if hasattr(facture, 'get_type_facture_display') else facture.type_facture,
            float(facture.montant_ht or 0),
            float(facture.montant_ttc or 0),
            facture.date_emission.strftime('%d/%m/%Y') if facture.date_emission else '',
            facture.get_statut_display() if hasattr(facture, 'get_statut_display') else facture.statut,
        ])

    return data


def _generate_kml_content(sites):
    """
    Génère le contenu KML pour les sites
    """
    kml_header = '''<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
  <Document>
    <name>Sites Station FollowUp ONEE</name>
    <description>Export des sites de dessalement et déminéralisation</description>

    <!-- Styles -->
    <Style id="site_active">
      <IconStyle>
        <color>ff00ff00</color>
        <scale>1.2</scale>
        <Icon>
          <href>http://maps.google.com/mapfiles/kml/pushpin/grn-pushpin.png</href>
        </Icon>
      </IconStyle>
    </Style>

    <Style id="site_termine">
      <IconStyle>
        <color>ff0000ff</color>
        <scale>1.2</scale>
        <Icon>
          <href>http://maps.google.com/mapfiles/kml/pushpin/blue-pushpin.png</href>
        </Icon>
      </IconStyle>
    </Style>

    <Style id="site_attente">
      <IconStyle>
        <color>ff00ffff</color>
        <scale>1.2</scale>
        <Icon>
          <href>http://maps.google.com/mapfiles/kml/pushpin/ylw-pushpin.png</href>
        </Icon>
      </IconStyle>
    </Style>
'''

    kml_footer = '''  </Document>
</kml>'''

    placemarks = []
    for site in sites:
        if site.latitude and site.longitude:
            # Déterminer le style selon le statut
            style_id = "site_active"
            if hasattr(site, 'statut_site'):
                if site.statut_site == 'termine':
                    style_id = "site_termine"
                elif site.statut_site == 'en_attente':
                    style_id = "site_attente"

            placemark = f'''    <Placemark>
      <name>{site.code_station}</name>
      <description><![CDATA[
        <h3>{site.libelle}</h3>
        <p><strong>Région:</strong> {site.region or 'Non spécifiée'}</p>
        <p><strong>Province:</strong> {site.province or 'Non spécifiée'}</p>
        <p><strong>Budget:</strong> {site.budget_previsionnel or 0:,.0f} MAD</p>
        <p><strong>Avancement:</strong> {site.avancement or 0}%</p>
        <p><strong>Capacité:</strong> {getattr(site, 'capacite_en_lps', 0) or 0} L/s</p>
      ]]></description>
      <styleUrl>#{style_id}</styleUrl>
      <Point>
        <coordinates>{site.longitude},{site.latitude},0</coordinates>
      </Point>
    </Placemark>'''
            placemarks.append(placemark)

    return kml_header + '\n'.join(placemarks) + '\n' + kml_footer


def _process_json_export(export_job):
    """
    Traite un export JSON
    """
    # Récupérer les données selon le type
    if export_job.type_donnees == ExportJob.TypeDonnees.SITES:
        data = _get_sites_json_data(export_job)
    elif export_job.type_donnees == ExportJob.TypeDonnees.TASKS:
        data = _get_tasks_json_data(export_job)
    elif export_job.type_donnees == ExportJob.TypeDonnees.FACTURES:
        data = _get_factures_json_data(export_job)
    else:
        raise Exception(f"Type de données non supporté: {export_job.type_donnees}")

    # Créer le fichier JSON
    filename = f"export_{export_job.id}_{timezone.now().strftime('%Y%m%d_%H%M%S')}.json"
    filepath = os.path.join(settings.MEDIA_ROOT, 'exports', filename)

    # Créer le répertoire s'il n'existe pas
    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2, default=str)

    # Mettre à jour l'export job
    export_job.fichier_resultat.name = f'exports/{filename}'
    export_job.taille_fichier = os.path.getsize(filepath)
    export_job.nombre_enregistrements = len(data)
    export_job.save()


def _get_sites_json_data(export_job):
    """
    Récupère les données des sites au format JSON
    """
    sites_query = Site.objects.filter(is_active=True)

    # Appliquer les filtres
    if export_job.sites_inclus.exists():
        sites_query = sites_query.filter(id__in=export_job.sites_inclus.values_list('id', flat=True))

    sites = sites_query.order_by('code_station')

    data = []
    for site in sites:
        site_data = {
            'code_station': site.code_station,
            'libelle': site.libelle,
            'region': site.region,
            'province': site.province,
            'budget_previsionnel': float(site.budget_previsionnel or 0),
            'montant_facture': float(site.montant_facture or 0),
            'avancement': site.avancement or 0,
            'latitude': float(site.latitude) if site.latitude else None,
            'longitude': float(site.longitude) if site.longitude else None,
            'date_creation': site.date_creation.isoformat() if hasattr(site, 'date_creation') else None,
        }

        # Ajouter des champs conditionnels
        if hasattr(site, 'statut_site'):
            site_data['statut_site'] = site.statut_site

        if hasattr(site, 'capacite_en_lps'):
            site_data['capacite_en_lps'] = site.capacite_en_lps

        data.append(site_data)

    return data


@login_required
def download_export(request, pk):
    """
    Télécharger un fichier d'export
    """
    export_job = get_object_or_404(ExportJob, pk=pk)

    # Vérifier les permissions
    if request.user != export_job.created_by and request.user.role not in ['manager', 'superviseur']:
        messages.error(request, _('Accès refusé à cet export.'))
        return redirect('import_export:export_list')

    if export_job.statut != ExportJob.StatutExport.TERMINE or not export_job.fichier_resultat:
        messages.error(request, _('Le fichier d\'export n\'est pas disponible.'))
        return redirect('import_export:export_detail', pk=pk)

    if export_job.is_expired:
        messages.error(request, _('Ce fichier d\'export a expiré.'))
        return redirect('import_export:export_detail', pk=pk)

    # Retourner le fichier
    response = FileResponse(
        export_job.fichier_resultat.open('rb'),
        as_attachment=True,
        filename=os.path.basename(export_job.fichier_resultat.name)
    )

    return response


@login_required
def download_import_errors(request, pk):
    """
    Télécharger le fichier d'erreurs d'un import
    """
    import_job = get_object_or_404(ImportJob, pk=pk)

    # Vérifier les permissions
    if request.user != import_job.created_by and request.user.role not in ['manager', 'superviseur']:
        messages.error(request, _('Accès refusé à cet import.'))
        return redirect('import_export:import_list')

    if not import_job.fichier_erreurs:
        messages.error(request, _('Aucun fichier d\'erreurs disponible.'))
        return redirect('import_export:import_detail', pk=pk)

    # Retourner le fichier
    response = FileResponse(
        import_job.fichier_erreurs.open('rb'),
        as_attachment=True,
        filename=os.path.basename(import_job.fichier_erreurs.name)
    )

    return response


# ===== NOUVELLES VUES POUR L'IMPORT DES SITES =====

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
                # Créer la session d'import
                session = SiteImportSession.objects.create(
                    nom=nom,
                    description=description,
                    fichier_excel=fichier_excel,
                    utilisateur=request.user,
                    ignorer_doublons=ignorer_doublons,
                    mettre_a_jour_existants=mettre_a_jour_existants,
                    valider_coordonnees=valider_coordonnees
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
    sessions = SiteImportSession.objects.filter(
        utilisateur=request.user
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
        'statut_choices': SiteImportSession.StatutSession.choices,
        'current_statut': statut_filter,
        'search_query': search,
    }

    return render(request, 'import_export/site_import_list.html', context)


@login_required
def site_import_detail(request, pk):
    """
    Détail d'une session d'import de sites
    """
    session = get_object_or_404(SiteImportSession, pk=pk, utilisateur=request.user)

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
    session = get_object_or_404(SiteImportSession, pk=pk, utilisateur=request.user)

    if session.statut != SiteImportSession.StatutSession.INITIALISE:
        messages.error(request, "Cette session ne peut plus être analysée.")
        return redirect('import_export:site_import_detail', pk=pk)

    try:
        # Créer le service d'import
        service = SiteImportService(session)

        # Analyser le fichier
        df, analyse = service.analyser_fichier()

        messages.success(request, f"Analyse terminée: {analyse['nb_lignes']} lignes trouvées.")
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
    session = get_object_or_404(SiteImportSession, pk=pk, utilisateur=request.user)

    if session.statut != SiteImportSession.StatutSession.ANALYSE:
        messages.error(request, "Cette session doit d'abord être analysée.")
        return redirect('import_export:site_import_detail', pk=pk)

    try:
        # Créer le service d'import
        service = SiteImportService(session)

        # Analyser et valider le fichier
        if PANDAS_AVAILABLE:
            # Utiliser pandas si disponible
            df = pd.read_excel(
                session.fichier_excel.path,
                sheet_name=session.nom_feuille
            )
            df = service._nettoyer_dataframe(df)
            rapport_validation = service.valider_donnees(df)
        else:
            # Utiliser le service simplifié
            data, analyse = service.analyser_fichier()
            rapport_validation = service.valider_donnees(data)

        if rapport_validation['nb_erreurs'] == 0:
            messages.success(request, f"Validation réussie: {rapport_validation['nb_lignes_valides']} lignes valides.")
        else:
            messages.warning(request, f"Validation terminée avec {rapport_validation['nb_erreurs']} erreurs et {rapport_validation['nb_avertissements']} avertissements.")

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
    session = get_object_or_404(SiteImportSession, pk=pk, utilisateur=request.user)

    if session.statut != SiteImportSession.StatutSession.VALIDATION:
        messages.error(request, "Cette session doit d'abord être validée.")
        return redirect('import_export:site_import_detail', pk=pk)

    if session.nb_erreurs > 0:
        messages.error(request, "Impossible d'importer: des erreurs de validation existent.")
        return redirect('import_export:site_import_detail', pk=pk)

    try:
        # Créer le service d'import
        service = SiteImportService(session)

        # Importer les sites
        if PANDAS_AVAILABLE:
            # Utiliser pandas si disponible
            df = pd.read_excel(
                session.fichier_excel.path,
                sheet_name=session.nom_feuille
            )
            df = service._nettoyer_dataframe(df)
            rapport_import = service.importer_sites(df)
        else:
            # Utiliser le service simplifié
            data, analyse = service.analyser_fichier()
            rapport_import = service.importer_sites(data)

        if 'erreurs_import' in rapport_import:
            messages.warning(request, f"Import terminé avec des erreurs: {rapport_import['sites_importes']} sites importés.")
        else:
            messages.success(request, rapport_import['message'])

        return redirect('import_export:site_import_detail', pk=pk)

    except Exception as e:
        messages.error(request, f"Erreur lors de l'import: {e}")
        return redirect('import_export:site_import_detail', pk=pk)


@login_required
def site_import_download_rapport(request, pk):
    """
    Télécharger le rapport d'import
    """
    session = get_object_or_404(SiteImportSession, pk=pk, utilisateur=request.user)

    if not session.fichier_rapport:
        messages.error(request, "Aucun rapport disponible.")
        return redirect('import_export:site_import_detail', pk=pk)

    response = FileResponse(
        session.fichier_rapport.open('rb'),
        as_attachment=True,
        filename=f"rapport_import_{session.nom}_{session.id}.json"
    )

    return response


@login_required
def site_import_download_erreurs(request, pk):
    """
    Télécharger le fichier d'erreurs
    """
    session = get_object_or_404(SiteImportSession, pk=pk, utilisateur=request.user)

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
    Exporter les sites vers Excel
    """
    if request.method == 'POST':
        # Récupérer les paramètres
        sites_ids = request.POST.getlist('sites')
        nom_fichier = request.POST.get('nom_fichier', '').strip()

        try:
            # Récupérer les sites
            if sites_ids:
                sites_queryset = Site.objects.filter(id__in=sites_ids)
            else:
                sites_queryset = Site.objects.all()

            if not sites_queryset.exists():
                messages.error(request, "Aucun site sélectionné pour l'export.")
                return redirect('import_export:site_export_excel')

            # Créer le service d'export
            service = SiteExportService()

            # Exporter les sites
            fichier_excel, nom_fichier_genere = service.exporter_sites(
                sites_queryset,
                nom_fichier or None
            )

            # Retourner le fichier
            response = HttpResponse(
                fichier_excel.getvalue(),
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            response['Content-Disposition'] = f'attachment; filename="{nom_fichier_genere}"'

            return response

        except Exception as e:
            messages.error(request, f"Erreur lors de l'export: {e}")
            return redirect('import_export:site_export_excel')

    # GET - Afficher le formulaire
    sites = Site.objects.all().order_by('code_station')

    context = {
        'sites': sites,
    }

    return render(request, 'import_export/site_export_excel.html', context)


@login_required
def site_import_api_status(request, pk):
    """
    API pour récupérer le statut d'une session d'import (AJAX)
    """
    session = get_object_or_404(SiteImportSession, pk=pk, utilisateur=request.user)

    data = {
        'statut': session.statut,
        'statut_display': session.get_statut_display(),
        'progression': session.progression,
        'nb_lignes_total': session.nb_lignes_total,
        'nb_lignes_analysees': session.nb_lignes_analysees,
        'nb_lignes_valides': session.nb_lignes_valides,
        'nb_lignes_importees': session.nb_lignes_importees,
        'nb_erreurs': session.nb_erreurs,
        'nb_avertissements': session.nb_avertissements,
        'taux_reussite': session.taux_reussite,
        'duree_execution': str(session.duree_execution) if session.duree_execution else None,
        'est_termine': session.statut in [
            SiteImportSession.StatutSession.TERMINE,
            SiteImportSession.StatutSession.ERREUR,
            SiteImportSession.StatutSession.ANNULE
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

            if format_export == 'excel':
                response = export_service.exporter_sites_excel(sites, options)
            elif format_export == 'csv':
                response = export_service.exporter_sites_csv(sites, options)
            elif format_export == 'json':
                response = export_service.exporter_sites_json(sites, options)
            else:
                messages.error(request, 'Format d\'export non supporté')
                return redirect('import_export:site_export_excel_simple')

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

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

# Imports pour pandas
try:
    import pandas as pd
    PANDAS_AVAILABLE = True
    from .services import SiteImportService, SiteExportService
except ImportError:
    PANDAS_AVAILABLE = False
    from .services_simple import SimpleImportService as SiteImportService
    # Fallback pour SiteExportService si pandas n'est pas disponible
    SiteExportService = None

from .models import FormatImportExport, ImportExportSession, SiteImportSession
from sites.models import Site
from tasks.models import Task
from finance.models import Facture
from users.decorators import role_required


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
            if SiteExportService is None:
                messages.error(request, "Service d'export non disponible. Veuillez installer pandas.")
                return redirect('import_export:site_export_excel')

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

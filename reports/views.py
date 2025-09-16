from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse, FileResponse
from django.db.models import Sum, Count, Q, F, Avg
from django.utils.translation import gettext_lazy as _
from django.core.paginator import Paginator
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from django.template.loader import render_to_string
from django.conf import settings
import json
import os
from datetime import datetime, timedelta
from decimal import Decimal

# Imports pour génération de rapports
try:
    import openpyxl
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    from openpyxl.utils import get_column_letter
    EXCEL_AVAILABLE = True
except ImportError:
    EXCEL_AVAILABLE = False

try:
    from weasyprint import HTML, CSS
    from weasyprint.text.fonts import FontConfiguration
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

from .models import TypeRapport, Rapport
from sites.models import Site
from finance.models import Budget, Facture
from tasks.models import Task
from users.decorators import role_required


@login_required
def reports_dashboard(request):
    """
    Dashboard des rapports
    """
    # Statistiques des rapports
    stats = {
        'total_rapports': Rapport.objects.count(),
        'rapports_mois': Rapport.objects.filter(
            date_generation__gte=timezone.now() - timedelta(days=30)
        ).count(),
        'rapports_termines': Rapport.objects.filter(
            statut=Rapport.StatutRapport.TERMINE
        ).count(),
        'rapports_erreur': Rapport.objects.filter(
            statut=Rapport.StatutRapport.ERREUR
        ).count(),
    }

    # Types de rapports disponibles
    types_rapports = TypeRapport.objects.all().order_by('nom')

    # Rapports récents
    rapports_recents = Rapport.objects.select_related(
        'type_rapport', 'generated_by'
    ).order_by('-date_generation')[:10]

    # Rapports populaires (les plus générés)
    rapports_populaires = TypeRapport.objects.annotate(
        nb_generations=Count('rapports')
    ).filter(nb_generations__gt=0).order_by('-nb_generations')[:5]

    context = {
        'stats': stats,
        'types_rapports': types_rapports,
        'rapports_recents': rapports_recents,
        'rapports_populaires': rapports_populaires,
        'excel_available': EXCEL_AVAILABLE,
        'pdf_available': PDF_AVAILABLE,
    }

    return render(request, 'reports/dashboard.html', context)


@login_required
def rapport_list(request):
    """
    Liste des rapports générés
    """
    rapports = Rapport.objects.select_related(
        'type_rapport', 'generated_by'
    ).order_by('-date_generation')

    # Filtres
    type_id = request.GET.get('type', '')
    statut = request.GET.get('statut', '')
    format_rapport = request.GET.get('format', '')

    if type_id:
        rapports = rapports.filter(type_rapport_id=type_id)

    if statut:
        rapports = rapports.filter(statut=statut)

    if format_rapport:
        rapports = rapports.filter(format_rapport=format_rapport)

    # Pagination
    paginator = Paginator(rapports, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Données pour les filtres
    types_rapports = TypeRapport.objects.all().order_by('nom')

    context = {
        'page_obj': page_obj,
        'types_rapports': types_rapports,
        'current_filters': {
            'type': type_id,
            'statut': statut,
            'format': format_rapport,
        }
    }

    return render(request, 'reports/rapport_list.html', context)


@login_required
def rapport_detail(request, pk):
    """
    Détail d'un rapport
    """
    rapport = get_object_or_404(Rapport, pk=pk)

    # Vérifier les permissions
    if request.user != rapport.generated_by and request.user.role not in ['manager', 'superviseur']:
        messages.error(request, _('Accès refusé à ce rapport.'))
        return redirect('reports:rapport_list')

    context = {
        'rapport': rapport,
        'can_download': rapport.statut == Rapport.StatutRapport.TERMINE and rapport.fichier_resultat,
        'can_regenerate': request.user.role in ['manager', 'superviseur'],
    }

    return render(request, 'reports/rapport_detail.html', context)


@login_required
def generate_report(request, type_id):
    """
    Générer un nouveau rapport
    """
    type_rapport = get_object_or_404(TypeRapport, pk=type_id)

    # Vérifier les permissions
    if request.user.role not in type_rapport.roles_autorises:
        messages.error(request, _('Vous n\'êtes pas autorisé à générer ce type de rapport.'))
        return redirect('reports:dashboard')

    if request.method == 'POST':
        # Récupérer les paramètres du formulaire
        titre = request.POST.get('titre', f'{type_rapport.nom} - {timezone.now().strftime("%d/%m/%Y")}')
        format_rapport = request.POST.get('format', 'pdf')
        date_debut = request.POST.get('date_debut')
        date_fin = request.POST.get('date_fin')
        sites_ids = request.POST.getlist('sites')

        # Créer le rapport
        rapport = Rapport.objects.create(
            titre=titre,
            type_rapport=type_rapport,
            format_rapport=format_rapport,
            date_debut=date_debut if date_debut else None,
            date_fin=date_fin if date_fin else None,
            generated_by=request.user,
            parametres={
                'sites_ids': sites_ids,
                'user_id': request.user.id,
                'generation_date': timezone.now().isoformat(),
            }
        )

        # Ajouter les sites sélectionnés
        if sites_ids:
            rapport.sites_inclus.set(sites_ids)

        # Générer le rapport en arrière-plan (ici on le fait directement)
        try:
            _generate_report_content(rapport)
            messages.success(request, _('Rapport généré avec succès.'))
            return redirect('reports:rapport_detail', pk=rapport.pk)
        except Exception as e:
            rapport.statut = Rapport.StatutRapport.ERREUR
            rapport.message_erreur = str(e)
            rapport.save()
            messages.error(request, _('Erreur lors de la génération du rapport: {}').format(str(e)))

    # Sites disponibles pour le filtre
    sites = Site.objects.filter(is_active=True).order_by('code_station')

    context = {
        'type_rapport': type_rapport,
        'sites': sites,
        'formats_disponibles': [
            ('pdf', 'PDF') if PDF_AVAILABLE else None,
            ('excel', 'Excel') if EXCEL_AVAILABLE else None,
            ('html', 'HTML'),
        ],
    }

    # Filtrer les formats None
    context['formats_disponibles'] = [f for f in context['formats_disponibles'] if f]

    return render(request, 'reports/generate_report.html', context)


def _generate_report_content(rapport):
    """
    Génère le contenu du rapport selon son type
    """
    if rapport.type_rapport.nom == 'Rapport Exécutif':
        return _generate_executive_report(rapport)
    elif rapport.type_rapport.nom == 'Rapport Financier':
        return _generate_financial_report(rapport)
    elif rapport.type_rapport.nom == 'Rapport d\'Avancement':
        return _generate_progress_report(rapport)
    else:
        return _generate_generic_report(rapport)


def _generate_executive_report(rapport):
    """
    Génère un rapport exécutif
    """
    # Collecter les données
    sites = rapport.sites_inclus.all() if rapport.sites_inclus.exists() else Site.objects.filter(is_active=True)

    # Statistiques globales
    stats = {
        'total_sites': sites.count(),
        'sites_actifs': sites.filter(statut='en_execution').count(),
        'sites_termines': sites.filter(statut='livre').count(),
        'budget_total': sites.aggregate(total=Sum('budget_previsionnel'))['total'] or 0,
        'montant_facture': sites.aggregate(total=Sum('montant_facture'))['total'] or 0,
        'montant_paye': sites.aggregate(total=Sum('montant_paye'))['total'] or 0,
        'avancement_moyen': sites.aggregate(avg=Avg('avancement'))['avg'] or 0,
    }

    # Données par région
    regions_stats = sites.values('region').annotate(
        nb_sites=Count('id'),
        budget_total=Sum('budget_previsionnel'),
        avancement_moyen=Avg('avancement')
    ).order_by('region')

    # Sites en retard
    sites_retard = sites.filter(
        date_de_fin_contractuelle__lt=timezone.now().date(),
        statut__in=['en_execution', 'en_preparation']
    )

    context = {
        'rapport': rapport,
        'stats': stats,
        'regions_stats': regions_stats,
        'sites_retard': sites_retard,
        'sites': sites[:10],  # Top 10 sites
        'date_generation': timezone.now(),
    }

    if rapport.format_rapport == 'excel':
        return _generate_excel_report(rapport, context, 'executive')
    elif rapport.format_rapport == 'pdf':
        return _generate_pdf_report(rapport, context, 'executive')
    else:
        return _generate_html_report(rapport, context, 'executive')


def _generate_financial_report(rapport):
    """
    Génère un rapport financier
    """
    sites = rapport.sites_inclus.all() if rapport.sites_inclus.exists() else Site.objects.filter(is_active=True)

    # Données financières
    financial_data = {
        'budget_total': sites.aggregate(total=Sum('budget_previsionnel'))['total'] or 0,
        'montant_engage': sites.aggregate(total=Sum('montant_facture'))['total'] or 0,
        'montant_realise': sites.aggregate(total=Sum('montant_paye'))['total'] or 0,
        'nb_factures': Facture.objects.filter(site__in=sites).count(),
        'factures_payees': Facture.objects.filter(
            site__in=sites,
            statut=Facture.StatutFacture.PAYEE
        ).count(),
    }

    # Calculs des taux
    if financial_data['budget_total'] > 0:
        financial_data['taux_engagement'] = (financial_data['montant_engage'] / financial_data['budget_total']) * 100
        financial_data['taux_realisation'] = (financial_data['montant_realise'] / financial_data['budget_total']) * 100
    else:
        financial_data['taux_engagement'] = 0
        financial_data['taux_realisation'] = 0

    # Sites par statut financier
    sites_depassement = sites.filter(montant_facture__gt=F('budget_previsionnel'))
    sites_alerte = sites.filter(
        montant_facture__gt=F('budget_previsionnel') * 0.8,
        montant_facture__lte=F('budget_previsionnel')
    )

    # Factures en retard
    factures_retard = Facture.objects.filter(
        site__in=sites,
        date_echeance__lt=timezone.now().date(),
        statut__in=[Facture.StatutFacture.EMISE, Facture.StatutFacture.ENVOYEE]
    )

    context = {
        'rapport': rapport,
        'financial_data': financial_data,
        'sites_depassement': sites_depassement,
        'sites_alerte': sites_alerte,
        'factures_retard': factures_retard,
        'sites': sites,
        'date_generation': timezone.now(),
    }

    if rapport.format_rapport == 'excel':
        return _generate_excel_report(rapport, context, 'financial')
    elif rapport.format_rapport == 'pdf':
        return _generate_pdf_report(rapport, context, 'financial')
    else:
        return _generate_html_report(rapport, context, 'financial')


def _generate_progress_report(rapport):
    """
    Génère un rapport d'avancement
    """
    sites = rapport.sites_inclus.all() if rapport.sites_inclus.exists() else Site.objects.filter(is_active=True)

    # Données d'avancement
    progress_data = {
        'avancement_moyen': sites.aggregate(avg=Avg('avancement'))['avg'] or 0,
        'sites_en_cours': sites.filter(statut='en_execution').count(),
        'sites_termines': sites.filter(statut='livre').count(),
        'sites_en_retard': sites.filter(
            date_de_fin_contractuelle__lt=timezone.now().date(),
            statut__in=['en_execution', 'en_preparation']
        ).count(),
    }

    # Tâches associées
    tasks = Task.objects.filter(site__in=sites)
    tasks_stats = {
        'total_tasks': tasks.count(),
        'tasks_completed': tasks.filter(statut='termine').count(),
        'tasks_in_progress': tasks.filter(statut='en_cours').count(),
        'tasks_overdue': tasks.filter(
            date_echeance__lt=timezone.now().date(),
            statut__in=['en_cours', 'en_attente']
        ).count(),
    }

    # Avancement par région
    regions_progress = sites.values('region').annotate(
        nb_sites=Count('id'),
        avancement_moyen=Avg('avancement'),
        sites_termines=Count('id', filter=Q(statut='livre'))
    ).order_by('region')

    context = {
        'rapport': rapport,
        'progress_data': progress_data,
        'tasks_stats': tasks_stats,
        'regions_progress': regions_progress,
        'sites': sites,
        'date_generation': timezone.now(),
    }

    if rapport.format_rapport == 'excel':
        return _generate_excel_report(rapport, context, 'progress')
    elif rapport.format_rapport == 'pdf':
        return _generate_pdf_report(rapport, context, 'progress')
    else:
        return _generate_html_report(rapport, context, 'progress')


def _generate_excel_report(rapport, context, report_type):
    """
    Génère un rapport Excel
    """
    if not EXCEL_AVAILABLE:
        raise Exception("openpyxl n'est pas installé")

    # Créer le workbook
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Rapport"

    # Styles
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    # En-tête du rapport
    ws['A1'] = rapport.titre
    ws['A1'].font = Font(bold=True, size=16)
    ws['A2'] = f"Généré le: {timezone.now().strftime('%d/%m/%Y %H:%M')}"
    ws['A3'] = f"Par: {rapport.generated_by.get_full_name() or rapport.generated_by.email}"

    row = 5

    if report_type == 'executive':
        # Statistiques globales
        ws[f'A{row}'] = "STATISTIQUES GLOBALES"
        ws[f'A{row}'].font = header_font
        ws[f'A{row}'].fill = header_fill
        row += 1

        stats = context['stats']
        for key, value in stats.items():
            ws[f'A{row}'] = key.replace('_', ' ').title()
            ws[f'B{row}'] = value
            row += 1

        row += 2

        # Sites
        ws[f'A{row}'] = "SITES"
        ws[f'A{row}'].font = header_font
        ws[f'A{row}'].fill = header_fill
        row += 1

        # En-têtes des colonnes
        headers = ['Code Site', 'Libellé', 'Région', 'Statut', 'Avancement (%)', 'Budget (MAD)']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=row, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.border = border
        row += 1

        # Données des sites
        for site in context['sites']:
            ws.cell(row=row, column=1, value=site.code_station)
            ws.cell(row=row, column=2, value=site.libelle)
            ws.cell(row=row, column=3, value=site.region)
            ws.cell(row=row, column=4, value=site.get_statut_display())
            ws.cell(row=row, column=5, value=site.avancement)
            ws.cell(row=row, column=6, value=float(site.budget_previsionnel))

            # Appliquer les bordures
            for col in range(1, 7):
                ws.cell(row=row, column=col).border = border
            row += 1

    elif report_type == 'financial':
        # Données financières
        ws[f'A{row}'] = "DONNÉES FINANCIÈRES"
        ws[f'A{row}'].font = header_font
        ws[f'A{row}'].fill = header_fill
        row += 1

        financial_data = context['financial_data']
        for key, value in financial_data.items():
            ws[f'A{row}'] = key.replace('_', ' ').title()
            ws[f'B{row}'] = value
            row += 1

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
    filename = f"rapport_{rapport.id}_{timezone.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    filepath = os.path.join(settings.MEDIA_ROOT, 'rapports', filename)

    # Créer le répertoire s'il n'existe pas
    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    wb.save(filepath)

    # Mettre à jour le rapport
    rapport.fichier_resultat.name = f'rapports/{filename}'
    rapport.taille_fichier = os.path.getsize(filepath)
    rapport.statut = Rapport.StatutRapport.TERMINE
    rapport.date_completion = timezone.now()
    rapport.save()

    return filepath


def _generate_pdf_report(rapport, context, report_type):
    """
    Génère un rapport PDF
    """
    if not PDF_AVAILABLE:
        # Fallback vers HTML si WeasyPrint n'est pas disponible
        return _generate_html_report(rapport, context, report_type)

    # Générer le HTML
    template_name = f'reports/pdf/{report_type}_report.html'
    html_content = render_to_string(template_name, context)

    # Générer le PDF
    filename = f"rapport_{rapport.id}_{timezone.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    filepath = os.path.join(settings.MEDIA_ROOT, 'rapports', filename)

    # Créer le répertoire s'il n'existe pas
    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    # Configuration des polices
    font_config = FontConfiguration()

    # CSS pour le PDF
    css_content = """
    @page {
        size: A4;
        margin: 2cm;
    }
    body {
        font-family: Arial, sans-serif;
        font-size: 12px;
        line-height: 1.4;
    }
    .header {
        text-align: center;
        border-bottom: 2px solid #366092;
        padding-bottom: 10px;
        margin-bottom: 20px;
    }
    .stats-table {
        width: 100%;
        border-collapse: collapse;
        margin-bottom: 20px;
    }
    .stats-table th, .stats-table td {
        border: 1px solid #ddd;
        padding: 8px;
        text-align: left;
    }
    .stats-table th {
        background-color: #366092;
        color: white;
    }
    """

    # Générer le PDF
    HTML(string=html_content).write_pdf(
        filepath,
        stylesheets=[CSS(string=css_content)],
        font_config=font_config
    )

    # Mettre à jour le rapport
    rapport.fichier_resultat.name = f'rapports/{filename}'
    rapport.taille_fichier = os.path.getsize(filepath)
    rapport.statut = Rapport.StatutRapport.TERMINE
    rapport.date_completion = timezone.now()
    rapport.save()

    return filepath


def _generate_html_report(rapport, context, report_type):
    """
    Génère un rapport HTML
    """
    template_name = f'reports/html/{report_type}_report.html'
    html_content = render_to_string(template_name, context)

    # Sauvegarder le fichier HTML
    filename = f"rapport_{rapport.id}_{timezone.now().strftime('%Y%m%d_%H%M%S')}.html"
    filepath = os.path.join(settings.MEDIA_ROOT, 'rapports', filename)

    # Créer le répertoire s'il n'existe pas
    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(html_content)

    # Mettre à jour le rapport
    rapport.fichier_resultat.name = f'rapports/{filename}'
    rapport.taille_fichier = os.path.getsize(filepath)
    rapport.statut = Rapport.StatutRapport.TERMINE
    rapport.date_completion = timezone.now()
    rapport.save()

    return filepath


def _generate_generic_report(rapport):
    """
    Génère un rapport générique
    """
    sites = rapport.sites_inclus.all() if rapport.sites_inclus.exists() else Site.objects.filter(is_active=True)

    context = {
        'rapport': rapport,
        'sites': sites,
        'date_generation': timezone.now(),
    }

    return _generate_html_report(rapport, context, 'generic')


@login_required
def download_report(request, pk):
    """
    Télécharger un rapport généré
    """
    rapport = get_object_or_404(Rapport, pk=pk)

    # Vérifier les permissions
    if request.user != rapport.generated_by and request.user.role not in ['manager', 'superviseur']:
        messages.error(request, _('Accès refusé à ce rapport.'))
        return redirect('reports:rapport_list')

    if rapport.statut != Rapport.StatutRapport.TERMINE or not rapport.fichier_resultat:
        messages.error(request, _('Le rapport n\'est pas disponible au téléchargement.'))
        return redirect('reports:rapport_detail', pk=pk)

    # Retourner le fichier
    response = FileResponse(
        rapport.fichier_resultat.open('rb'),
        as_attachment=True,
        filename=os.path.basename(rapport.fichier_resultat.name)
    )

    return response

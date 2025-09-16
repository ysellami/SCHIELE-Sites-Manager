from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Count
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from django.template.loader import render_to_string
from django.urls import reverse

from .models import Task, TaskCategory
from .forms import TaskForm, TaskFilterForm, TaskQuickCreateForm
from sites.models import Site


@login_required
def kanban_view(request):
    """
    Vue Kanban des tâches
    """
    # Filtres
    site_id = request.GET.get('site')
    assignee_id = request.GET.get('assignee')
    category_id = request.GET.get('category')
    my_tasks = request.GET.get('my_tasks') == '1'

    # Base queryset
    tasks = Task.objects.select_related('site', 'assignee', 'categorie')

    # Appliquer les filtres
    if site_id:
        tasks = tasks.filter(site_id=site_id)

    if assignee_id:
        tasks = tasks.filter(assignee_id=assignee_id)

    if category_id:
        tasks = tasks.filter(category_id=category_id)

    if my_tasks:
        tasks = tasks.filter(assignee=request.user)

    # Organiser par statut
    tasks_by_status = {
        'a_faire': tasks.filter(statut='a_faire').order_by('priorite', 'date_echeance'),
        'en_cours': tasks.filter(statut='en_cours').order_by('priorite', 'date_echeance'),
        'en_attente': tasks.filter(statut='en_attente').order_by('priorite', 'date_echeance'),
        'en_revision': tasks.filter(statut='en_revision').order_by('priorite', 'date_echeance'),
        'terminee': tasks.filter(statut='terminee').order_by('-updated_at')[:20],  # Limiter les terminées
    }

    # Statistiques
    stats = {
        'a_faire': tasks.filter(statut='a_faire').count(),
        'en_cours': tasks.filter(statut='en_cours').count(),
        'en_attente': tasks.filter(statut='en_attente').count(),
        'en_revision': tasks.filter(statut='en_revision').count(),
        'terminee': tasks.filter(statut='terminee').count(),
    }

    # Données pour les filtres
    sites = Site.objects.all().order_by('code_station')
    categories = TaskCategory.objects.all().order_by('nom')

    context = {
        'tasks_by_status': tasks_by_status,
        'stats': stats,
        'sites': sites,
        'categories': categories,
        'current_filters': {
            'site': site_id,
            'assignee': assignee_id,
            'category': category_id,
            'my_tasks': my_tasks,
        }
    }

    return render(request, 'tasks/kanban.html', context)


@login_required
def task_create(request):
    """
    Créer une nouvelle tâche
    """
    if request.method == 'POST':
        form = TaskForm(request.POST, user=request.user)
        if form.is_valid():
            task = form.save(commit=False)
            task.created_by = request.user
            task.save()
            messages.success(request, f'Tâche "{task.titre}" créée avec succès.')
            return redirect('tasks:kanban')
    else:
        form = TaskForm(user=request.user)

    context = {
        'form': form,
        'title': 'Créer une tâche'
    }
    return render(request, 'tasks/task_form.html', context)


@login_required
def task_edit(request, pk):
    """
    Modifier une tâche
    """
    task = get_object_or_404(Task, pk=pk)

    if request.method == 'POST':
        form = TaskForm(request.POST, instance=task, user=request.user)
        if form.is_valid():
            task = form.save(commit=False)
            task.updated_by = request.user
            task.save()
            messages.success(request, f'Tâche "{task.titre}" modifiée avec succès.')
            return redirect('tasks:kanban')
    else:
        form = TaskForm(instance=task, user=request.user)

    context = {
        'form': form,
        'task': task,
        'title': f'Modifier la tâche: {task.titre}'
    }
    return render(request, 'tasks/task_form.html', context)


@login_required
def task_detail(request, pk):
    """
    Détail d'une tâche
    """
    task = get_object_or_404(Task, pk=pk)

    context = {
        'task': task,
        'title': task.titre
    }
    return render(request, 'tasks/task_detail.html', context)


@login_required
def task_delete(request, pk):
    """
    Supprimer une tâche
    """
    task = get_object_or_404(Task, pk=pk)

    if request.method == 'POST':
        task_title = task.titre
        task.delete()
        messages.success(request, f'Tâche "{task_title}" supprimée avec succès.')
        return redirect('tasks:kanban')

    context = {
        'task': task,
        'title': f'Supprimer la tâche: {task.titre}'
    }
    return render(request, 'tasks/task_confirm_delete.html', context)


@login_required
@require_http_methods(["POST"])
def task_quick_create(request):
    """
    Création rapide de tâche via HTMX
    """
    form = TaskQuickCreateForm(request.POST, user=request.user)

    if form.is_valid():
        task = form.save(commit=False)
        task.created_by = request.user
        task.statut = 'a_faire'  # Par défaut
        task.save()

        # Retourner la carte de la tâche
        html = render_to_string('tasks/partials/kanban_card.html', {
            'task': task,
            'request': request
        })

        return JsonResponse({
            'success': True,
            'html': html,
            'task_id': task.id,
            'status': task.statut
        })

    # Retourner les erreurs
    return JsonResponse({
        'success': False,
        'errors': form.errors
    })


@login_required
@require_http_methods(["POST"])
def task_move(request):
    """
    Déplacer une tâche d'un statut à un autre (HTMX)
    """
    task_id = request.POST.get('task_id')
    new_status = request.POST.get('new_status')

    if not task_id or not new_status:
        return JsonResponse({'error': 'Paramètres manquants'}, status=400)

    try:
        task = get_object_or_404(Task, id=task_id)

        # Vérifier les permissions
        if not request.user.can_edit_task(task):
            return JsonResponse({'error': 'Permissions insuffisantes'}, status=403)

        # Valider le nouveau statut
        valid_statuses = [choice[0] for choice in Task.STATUT_CHOICES]
        if new_status not in valid_statuses:
            return JsonResponse({'error': 'Statut invalide'}, status=400)

        # Mettre à jour la tâche
        old_status = task.statut
        task.statut = new_status
        task.updated_by = request.user

        # Mettre à jour les dates selon le statut
        if new_status == 'en_cours' and old_status != 'en_cours':
            task.date_debut_reelle = timezone.now().date()
        elif new_status == 'terminee' and old_status != 'terminee':
            task.date_fin_reelle = timezone.now().date()
            task.progression = 100

        task.save()

        return JsonResponse({
            'success': True,
            'message': f'Tâche déplacée vers "{task.get_statut_display()}"',
            'task_id': task.id,
            'old_status': old_status,
            'new_status': new_status,
        })

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def task_detail(request, pk):
    """
    Détail d'une tâche
    """
    task = get_object_or_404(Task, pk=pk)

    # Tâches liées
    related_tasks = Task.objects.filter(
        site=task.site,
        category=task.category
    ).exclude(id=task.id)[:5]

    context = {
        'task': task,
        'related_tasks': related_tasks,
    }

    return render(request, 'tasks/task_detail.html', context)


@login_required
def task_list(request):
    """
    Liste moderne des tâches avec KPI et filtres avancés
    """
    from django.contrib.auth import get_user_model
    from datetime import datetime, timedelta

    User = get_user_model()
    tasks = Task.objects.select_related('site', 'assignee', 'categorie')

    # Calcul des KPI
    total_tasks = tasks.count()
    stats = {
        'total': total_tasks,
        'a_faire': tasks.filter(statut='a_faire').count(),
        'en_cours': tasks.filter(statut='en_cours').count(),
        'terminee': tasks.filter(statut='terminee').count(),
        'en_attente': tasks.filter(statut='en_attente').count(),
        'critique': tasks.filter(priorite='critique').count(),
    }

    # Filtres
    search = request.GET.get('search', '')
    if search:
        tasks = tasks.filter(
            Q(titre__icontains=search) |
            Q(description__icontains=search) |
            Q(site__code_station__icontains=search) |
            Q(site__libelle__icontains=search)
        )

    statut = request.GET.get('statut', '')
    if statut:
        tasks = tasks.filter(statut=statut)

    priorite = request.GET.get('priorite', '')
    if priorite:
        tasks = tasks.filter(priorite=priorite)

    assignee_id = request.GET.get('assignee', '')
    if assignee_id:
        tasks = tasks.filter(assignee_id=assignee_id)

    # Tri
    sort_by = request.GET.get('sort', '-date_creation')
    tasks = tasks.order_by(sort_by)

    # Pagination avec plus d'éléments par page
    from django.core.paginator import Paginator
    paginator = Paginator(tasks, 50)  # 50 tâches par page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Données pour les filtres
    statuts = Task.STATUT_CHOICES
    priorites = Task.PRIORITE_CHOICES
    users = User.objects.filter(is_active=True).order_by('first_name', 'last_name')

    # Dates pour les calculs d'urgence
    today = timezone.now().date()
    week_from_now = today + timedelta(days=7)

    context = {
        'page_obj': page_obj,
        'stats': stats,
        'statuts': statuts,
        'priorites': priorites,
        'users': users,
        'today': today,
        'week_from_now': week_from_now,
        'current_filters': {
            'search': search,
            'statut': statut,
            'priorite': priorite,
            'assignee': assignee_id,
            'sort': sort_by,
        }
    }

    return render(request, 'tasks/task_list_modern.html', context)


@login_required
def dashboard_view(request):
    """
    Vue dashboard des tâches avec statistiques et aperçu
    """
    from datetime import datetime, timedelta
    from django.db.models import Count, Q, Avg

    # Dates pour les calculs
    today = timezone.now().date()
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)
    week_from_now = today + timedelta(days=7)

    # Base queryset
    tasks = Task.objects.select_related('site', 'assignee', 'categorie')

    # Statistiques principales
    stats = {
        'total': tasks.count(),
        'a_faire': tasks.filter(statut='a_faire').count(),
        'en_cours': tasks.filter(statut='en_cours').count(),
        'en_attente': tasks.filter(statut='en_attente').count(),
        'en_revision': tasks.filter(statut='en_revision').count(),
        'terminee': tasks.filter(statut='terminee').count(),
        'annulee': tasks.filter(statut='annulee').count(),
    }

    # Statistiques avancées
    stats.update({
        'cette_semaine': tasks.filter(date_creation__gte=week_ago).count(),
        'ce_mois': tasks.filter(date_creation__gte=month_ago).count(),
        'en_cours_urgent': tasks.filter(
            statut='en_cours',
            date_echeance__lte=week_from_now,
            date_echeance__gte=today
        ).count(),
        'en_cours_retard': tasks.filter(
            statut='en_cours',
            date_echeance__lt=today
        ).count(),
        'terminee_semaine': tasks.filter(
            statut='terminee',
            updated_at__gte=week_ago
        ).count(),
        'en_retard': tasks.filter(
            date_echeance__lt=today,
            statut__in=['a_faire', 'en_cours', 'en_attente']
        ).count(),
        'critique_retard': tasks.filter(
            date_echeance__lt=today,
            priorite='critique',
            statut__in=['a_faire', 'en_cours', 'en_attente']
        ).count(),
    })

    # Taux de completion
    if stats['total'] > 0:
        stats['taux_completion'] = round((stats['terminee'] / stats['total']) * 100)
    else:
        stats['taux_completion'] = 0

    # Moyenne des jours de retard
    retard_tasks = tasks.filter(
        date_echeance__lt=today,
        statut__in=['a_faire', 'en_cours', 'en_attente']
    )
    if retard_tasks.exists():
        total_retard = sum([
            (today - task.date_echeance).days
            for task in retard_tasks
            if task.date_echeance
        ])
        stats['moyenne_retard'] = round(total_retard / retard_tasks.count()) if retard_tasks.count() > 0 else 0
    else:
        stats['moyenne_retard'] = 0

    # Tâches récentes (dernières 10)
    recent_tasks = tasks.order_by('-date_creation')[:10]

    # Sites et utilisateurs pour les filtres
    sites = Site.objects.all().order_by('code_station')
    categories = TaskCategory.objects.all().order_by('nom')

    context = {
        'stats': stats,
        'recent_tasks': recent_tasks,
        'sites': sites,
        'categories': categories,
        'today': today,
        'week_from_now': week_from_now,
    }

    return render(request, 'tasks/dashboard.html', context)


@login_required
def dashboard_data(request):
    """
    API endpoint pour mettre à jour les données du dashboard en temps réel
    """
    if not request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'error': 'Invalid request'}, status=400)

    from datetime import datetime, timedelta
    from django.db.models import Count, Q

    # Dates pour les calculs
    today = timezone.now().date()
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)
    week_from_now = today + timedelta(days=7)

    # Base queryset
    tasks = Task.objects.select_related('site', 'assignee', 'categorie')

    # Statistiques principales
    stats = {
        'total': tasks.count(),
        'a_faire': tasks.filter(statut='a_faire').count(),
        'en_cours': tasks.filter(statut='en_cours').count(),
        'en_attente': tasks.filter(statut='en_attente').count(),
        'en_revision': tasks.filter(statut='en_revision').count(),
        'terminee': tasks.filter(statut='terminee').count(),
        'en_retard': tasks.filter(
            date_echeance__lt=today,
            statut__in=['a_faire', 'en_cours', 'en_attente']
        ).count(),
    }

    # Tâches récentes
    recent_tasks_data = []
    recent_tasks = tasks.order_by('-date_creation')[:5]

    for task in recent_tasks:
        recent_tasks_data.append({
            'id': task.id,
            'titre': task.titre,
            'statut': task.statut,
            'priorite': task.priorite,
            'site': task.site.code_station if task.site else None,
            'assignee': task.assignee.get_full_name() if task.assignee else None,
            'date_creation': task.date_creation.isoformat(),
        })

    return JsonResponse({
        'stats': stats,
        'recent_tasks': recent_tasks_data,
        'timestamp': timezone.now().isoformat(),
    })

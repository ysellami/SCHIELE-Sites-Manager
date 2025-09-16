from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Count, Q
from django.utils.translation import gettext_lazy as _
from django.core.paginator import Paginator
from django.utils import timezone
from datetime import datetime, timedelta

from .models import Notification, TypeNotification, NotificationRule
from users.decorators import role_required


@login_required
def notifications_dashboard(request):
    """
    Dashboard Notifications
    """
    # Statistiques générales
    stats = {
        'total_notifications': Notification.objects.count(),
        'en_attente': Notification.objects.filter(
            statut=Notification.StatutNotification.EN_ATTENTE
        ).count(),
        'envoyees': Notification.objects.filter(
            statut=Notification.StatutNotification.ENVOYE
        ).count(),
        'echecs': Notification.objects.filter(
            statut=Notification.StatutNotification.ECHEC
        ).count(),
        'notifications_mois': Notification.objects.filter(
            created_at__gte=timezone.now() - timedelta(days=30)
        ).count(),
    }
    
    # Statistiques par type
    types_stats = TypeNotification.objects.filter(is_active=True).annotate(
        nb_notifications=Count('notifications')
    ).order_by('-nb_notifications')[:5]
    
    # Notifications récentes
    notifications_recentes = Notification.objects.select_related(
        'type_notification', 'destinataire'
    ).order_by('-created_at')[:10]
    
    # Notifications en échec
    notifications_echec = Notification.objects.filter(
        statut=Notification.StatutNotification.ECHEC
    ).select_related('type_notification', 'destinataire').order_by('-updated_at')[:5]
    
    # Règles actives
    regles_actives = NotificationRule.objects.filter(is_active=True)[:10]
    
    context = {
        'stats': stats,
        'types_stats': types_stats,
        'notifications_recentes': notifications_recentes,
        'notifications_echec': notifications_echec,
        'regles_actives': regles_actives,
    }
    
    return render(request, 'notifications/dashboard.html', context)


@login_required
def notification_list(request):
    """
    Liste des notifications
    """
    notifications = Notification.objects.select_related(
        'type_notification', 'destinataire', 'regle'
    ).order_by('-created_at')
    
    # Filtres
    statut = request.GET.get('statut', '')
    type_id = request.GET.get('type', '')
    priorite = request.GET.get('priorite', '')
    destinataire_id = request.GET.get('destinataire', '')
    
    if statut:
        notifications = notifications.filter(statut=statut)
    
    if type_id:
        notifications = notifications.filter(type_notification_id=type_id)
    
    if priorite:
        notifications = notifications.filter(priorite=priorite)
    
    if destinataire_id:
        notifications = notifications.filter(destinataire_id=destinataire_id)
    
    # Pagination
    paginator = Paginator(notifications, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Données pour les filtres
    types_notification = TypeNotification.objects.filter(is_active=True).order_by('nom')
    
    context = {
        'page_obj': page_obj,
        'types_notification': types_notification,
        'current_filters': {
            'statut': statut,
            'type': type_id,
            'priorite': priorite,
            'destinataire': destinataire_id,
        },
        'statut_choices': Notification.StatutNotification.choices,
        'priorite_choices': Notification.PrioriteNotification.choices,
    }
    
    return render(request, 'notifications/notification_list.html', context)


@login_required
def notification_detail(request, uuid):
    """
    Détail d'une notification
    """
    notification = get_object_or_404(
        Notification.objects.select_related(
            'type_notification', 'destinataire', 'regle'
        ),
        uuid=uuid
    )
    
    # Vérifier les permissions
    if (notification.destinataire != request.user and 
        request.user.role not in ['manager', 'superviseur']):
        messages.error(request, _('Accès refusé à cette notification.'))
        return redirect('notifications:notification_list')
    
    context = {
        'notification': notification,
        'can_resend': (
            notification.statut in [
                Notification.StatutNotification.ECHEC,
                Notification.StatutNotification.EN_ATTENTE
            ] and
            request.user.role in ['manager', 'superviseur']
        ),
    }
    
    return render(request, 'notifications/notification_detail.html', context)


@login_required
@role_required(['manager', 'superviseur'])
def notification_resend(request, uuid):
    """
    Renvoyer une notification
    """
    notification = get_object_or_404(Notification, uuid=uuid)
    
    if request.method == 'POST':
        try:
            # Réinitialiser le statut
            notification.statut = Notification.StatutNotification.EN_ATTENTE
            notification.date_programmee = timezone.now()
            notification.derniere_erreur = ''
            notification.save()
            
            # Envoyer immédiatement
            success = notification.envoyer()
            
            if success:
                messages.success(request, _('Notification renvoyée avec succès.'))
            else:
                messages.error(request, _('Échec du renvoi: {}').format(notification.derniere_erreur))
            
        except Exception as e:
            messages.error(request, _('Erreur lors du renvoi: {}').format(str(e)))
    
    return redirect('notifications:notification_detail', uuid=uuid)


@login_required
def my_notifications(request):
    """
    Mes notifications personnelles
    """
    notifications = Notification.objects.filter(
        destinataire=request.user
    ).select_related('type_notification').order_by('-created_at')
    
    # Filtres
    statut = request.GET.get('statut', '')
    if statut:
        notifications = notifications.filter(statut=statut)
    
    # Pagination
    paginator = Paginator(notifications, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'current_filters': {
            'statut': statut,
        },
        'statut_choices': Notification.StatutNotification.choices,
    }
    
    return render(request, 'notifications/my_notifications.html', context)

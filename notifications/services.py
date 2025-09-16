from django.utils import timezone
from django.contrib.auth import get_user_model
from django.db.models import Q
from datetime import datetime, timedelta
import logging

from .models import Notification, TypeNotification, NotificationRule
from sites.models import Site
from tasks.models import Task
from finance.models import Budget, Facture

User = get_user_model()
logger = logging.getLogger(__name__)


class NotificationService:
    """
    Service de gestion des notifications
    """
    
    def __init__(self):
        self.logger = logger
    
    def create_notification(self, type_notification, destinataire, titre, message, 
                          objet_type=None, objet_id=None, objet_url=None, 
                          priorite=Notification.PrioriteNotification.NORMALE,
                          delai_heures=None, donnees_contexte=None):
        """
        Créer une nouvelle notification
        """
        try:
            if isinstance(type_notification, str):
                type_notification = TypeNotification.objects.get(nom=type_notification)
            
            if delai_heures is None:
                delai_heures = type_notification.delai_defaut_heures
            
            date_programmee = timezone.now() + timedelta(hours=delai_heures)
            
            notification = Notification.objects.create(
                type_notification=type_notification,
                destinataire=destinataire,
                titre=titre,
                message=message,
                objet_type=objet_type,
                objet_id=objet_id,
                objet_url=objet_url,
                priorite=priorite,
                date_programmee=date_programmee,
                donnees_contexte=donnees_contexte or {}
            )
            
            self.logger.info(f"Notification créée: {notification.uuid}")
            return notification
            
        except Exception as e:
            self.logger.error(f"Erreur création notification: {e}")
            return None
    
    def process_pending_notifications(self):
        """
        Traiter les notifications en attente
        """
        notifications_due = Notification.objects.filter(
            statut=Notification.StatutNotification.EN_ATTENTE,
            date_programmee__lte=timezone.now()
        ).select_related('type_notification', 'destinataire')
        
        nb_traitees = 0
        
        for notification in notifications_due:
            try:
                success = notification.envoyer()
                if success:
                    nb_traitees += 1
                    self.logger.info(f"Notification envoyée: {notification.uuid}")
                else:
                    self.logger.error(f"Échec envoi notification: {notification.uuid} - {notification.derniere_erreur}")
            
            except Exception as e:
                self.logger.error(f"Erreur traitement notification {notification.uuid}: {e}")
        
        return nb_traitees
    
    def check_task_deadlines(self):
        """
        Vérifier les échéances des tâches et créer des notifications
        """
        try:
            # Tâches qui arrivent à échéance dans 24h
            tomorrow = timezone.now() + timedelta(days=1)
            tasks_due_soon = Task.objects.filter(
                date_echeance__date=tomorrow.date(),
                statut__in=['en_attente', 'en_cours']
            ).select_related('assigned_to', 'site')
            
            type_notification = TypeNotification.objects.get(nom='Rappel Échéance Tâche')
            
            for task in tasks_due_soon:
                if task.assigned_to:
                    # Vérifier si une notification n'existe pas déjà
                    existing = Notification.objects.filter(
                        type_notification=type_notification,
                        destinataire=task.assigned_to,
                        objet_type='task',
                        objet_id=task.id,
                        statut__in=[
                            Notification.StatutNotification.EN_ATTENTE,
                            Notification.StatutNotification.ENVOYE
                        ],
                        created_at__gte=timezone.now() - timedelta(days=1)
                    ).exists()
                    
                    if not existing:
                        self.create_notification(
                            type_notification=type_notification,
                            destinataire=task.assigned_to,
                            titre=f"Échéance proche: {task.titre}",
                            message=f"La tâche '{task.titre}' arrive à échéance demain ({task.date_echeance.strftime('%d/%m/%Y')}).",
                            objet_type='task',
                            objet_id=task.id,
                            objet_url=f"/tasks/{task.id}/",
                            priorite=Notification.PrioriteNotification.HAUTE,
                            delai_heures=0,  # Envoyer immédiatement
                            donnees_contexte={
                                'task': {
                                    'id': task.id,
                                    'titre': task.titre,
                                    'date_echeance': task.date_echeance.isoformat(),
                                    'site': task.site.code_site if task.site else None
                                }
                            }
                        )
            
            # Tâches en retard
            overdue_tasks = Task.objects.filter(
                date_echeance__lt=timezone.now(),
                statut__in=['en_attente', 'en_cours']
            ).select_related('assigned_to', 'site')
            
            type_notification_retard = TypeNotification.objects.get(nom='Tâche en Retard')
            
            for task in overdue_tasks:
                if task.assigned_to:
                    # Vérifier si une notification n'existe pas déjà cette semaine
                    existing = Notification.objects.filter(
                        type_notification=type_notification_retard,
                        destinataire=task.assigned_to,
                        objet_type='task',
                        objet_id=task.id,
                        created_at__gte=timezone.now() - timedelta(days=7)
                    ).exists()
                    
                    if not existing:
                        days_overdue = (timezone.now().date() - task.date_echeance.date()).days
                        
                        self.create_notification(
                            type_notification=type_notification_retard,
                            destinataire=task.assigned_to,
                            titre=f"Tâche en retard: {task.titre}",
                            message=f"La tâche '{task.titre}' est en retard de {days_overdue} jour(s).",
                            objet_type='task',
                            objet_id=task.id,
                            objet_url=f"/tasks/{task.id}/",
                            priorite=Notification.PrioriteNotification.CRITIQUE,
                            delai_heures=0,
                            donnees_contexte={
                                'task': {
                                    'id': task.id,
                                    'titre': task.titre,
                                    'date_echeance': task.date_echeance.isoformat(),
                                    'days_overdue': days_overdue,
                                    'site': task.site.code_site if task.site else None
                                }
                            }
                        )
            
            self.logger.info(f"Vérification échéances tâches terminée")
            
        except Exception as e:
            self.logger.error(f"Erreur vérification échéances tâches: {e}")
    
    def check_budget_alerts(self):
        """
        Vérifier les alertes budgétaires
        """
        try:
            # Budgets dépassés
            budgets_depasses = Budget.objects.filter(
                montant_engage__gt=models.F('montant_alloue')
            ).select_related('site')
            
            type_notification = TypeNotification.objects.get(nom='Budget Dépassé')
            
            # Obtenir les managers et superviseurs
            destinataires = User.objects.filter(
                role__in=['manager', 'superviseur'],
                is_active=True
            )
            
            for budget in budgets_depasses:
                depassement = budget.montant_engage - budget.montant_alloue
                pourcentage = (depassement / budget.montant_alloue) * 100
                
                for destinataire in destinataires:
                    # Vérifier si une notification n'existe pas déjà cette semaine
                    existing = Notification.objects.filter(
                        type_notification=type_notification,
                        destinataire=destinataire,
                        objet_type='budget',
                        objet_id=budget.id,
                        created_at__gte=timezone.now() - timedelta(days=7)
                    ).exists()
                    
                    if not existing:
                        self.create_notification(
                            type_notification=type_notification,
                            destinataire=destinataire,
                            titre=f"Budget dépassé: {budget.site.code_site if budget.site else 'Budget'}",
                            message=f"Le budget a été dépassé de {depassement:,.0f} MAD ({pourcentage:.1f}%).",
                            objet_type='budget',
                            objet_id=budget.id,
                            objet_url=f"/finance/budgets/{budget.id}/",
                            priorite=Notification.PrioriteNotification.CRITIQUE,
                            delai_heures=0,
                            donnees_contexte={
                                'budget': {
                                    'id': budget.id,
                                    'site': budget.site.code_site if budget.site else None,
                                    'montant_alloue': float(budget.montant_alloue),
                                    'montant_engage': float(budget.montant_engage),
                                    'depassement': float(depassement),
                                    'pourcentage': pourcentage
                                }
                            }
                        )
            
            self.logger.info(f"Vérification alertes budgétaires terminée")
            
        except Exception as e:
            self.logger.error(f"Erreur vérification alertes budgétaires: {e}")
    
    def notify_new_document(self, document):
        """
        Notifier la création d'un nouveau document
        """
        try:
            type_notification = TypeNotification.objects.get(nom='Nouveau Document')
            
            # Destinataires selon la catégorie du document
            destinataires = []
            
            if document.categorie.acces_public:
                # Tous les utilisateurs actifs
                destinataires = User.objects.filter(is_active=True)
            else:
                # Utilisateurs avec les rôles autorisés
                if document.categorie.roles_autorises:
                    destinataires = User.objects.filter(
                        role__in=document.categorie.roles_autorises,
                        is_active=True
                    )
            
            for destinataire in destinataires:
                # Ne pas notifier le créateur
                if destinataire != document.created_by:
                    self.create_notification(
                        type_notification=type_notification,
                        destinataire=destinataire,
                        titre=f"Nouveau document: {document.titre}",
                        message=f"Un nouveau document '{document.titre}' a été ajouté dans la catégorie '{document.categorie.nom}'.",
                        objet_type='document',
                        objet_id=document.id,
                        objet_url=f"/docs/documents/{document.uuid}/",
                        priorite=Notification.PrioriteNotification.NORMALE,
                        delai_heures=1,
                        donnees_contexte={
                            'document': {
                                'id': document.id,
                                'uuid': str(document.uuid),
                                'titre': document.titre,
                                'categorie': document.categorie.nom,
                                'created_by': document.created_by.get_full_name() if document.created_by else None
                            }
                        }
                    )
            
            self.logger.info(f"Notifications nouveau document créées: {document.uuid}")
            
        except Exception as e:
            self.logger.error(f"Erreur notification nouveau document: {e}")
    
    def cleanup_old_notifications(self, days=30):
        """
        Nettoyer les anciennes notifications
        """
        try:
            cutoff_date = timezone.now() - timedelta(days=days)
            
            # Supprimer les notifications envoyées anciennes
            deleted_count = Notification.objects.filter(
                statut=Notification.StatutNotification.ENVOYE,
                date_envoi__lt=cutoff_date
            ).delete()[0]
            
            # Annuler les notifications en attente expirées
            expired_count = Notification.objects.filter(
                statut=Notification.StatutNotification.EN_ATTENTE,
                date_programmee__lt=cutoff_date
            ).update(statut=Notification.StatutNotification.ANNULE)
            
            self.logger.info(f"Nettoyage notifications: {deleted_count} supprimées, {expired_count} annulées")
            
            return deleted_count + expired_count
            
        except Exception as e:
            self.logger.error(f"Erreur nettoyage notifications: {e}")
            return 0

from django.db import models
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from django.urls import reverse
from django.utils import timezone
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
import uuid
import json
from datetime import datetime, timedelta

User = get_user_model()


class TypeNotification(models.Model):
    """
    Types de notifications
    """
    
    class CategorieNotification(models.TextChoices):
        TACHE = 'tache', _('Tâche')
        BUDGET = 'budget', _('Budget')
        RAPPORT = 'rapport', _('Rapport')
        DOCUMENT = 'document', _('Document')
        SITE = 'site', _('Site')
        SYSTEME = 'systeme', _('Système')
    
    # Identification
    nom = models.CharField(_('Nom'), max_length=100, unique=True)
    description = models.TextField(_('Description'), blank=True)
    categorie = models.CharField(
        _('Catégorie'),
        max_length=20,
        choices=CategorieNotification.choices
    )
    
    # Configuration
    template_email = models.CharField(
        _('Template email'),
        max_length=200,
        help_text=_('Nom du template email (ex: notifications/task_reminder.html)')
    )
    template_sujet = models.CharField(
        _('Template sujet'),
        max_length=200,
        help_text=_('Template pour le sujet de l\'email')
    )
    
    # Paramètres
    is_active = models.BooleanField(_('Actif'), default=True)
    delai_defaut_heures = models.PositiveIntegerField(
        _('Délai par défaut (heures)'),
        default=24,
        help_text=_('Délai par défaut avant envoi de la notification')
    )
    
    # Destinataires par défaut
    roles_destinataires = models.JSONField(
        _('Rôles destinataires'),
        default=list,
        blank=True,
        help_text=_('Liste des rôles qui reçoivent ce type de notification')
    )
    
    # Métadonnées
    created_at = models.DateTimeField(_('Créé le'), auto_now_add=True)
    updated_at = models.DateTimeField(_('Modifié le'), auto_now=True)
    
    class Meta:
        verbose_name = _('Type de notification')
        verbose_name_plural = _('Types de notifications')
        ordering = ['categorie', 'nom']
    
    def __str__(self):
        return f"{self.nom} ({self.get_categorie_display()})"


class NotificationRule(models.Model):
    """
    Règles de notifications automatiques
    """
    
    class TypeRegle(models.TextChoices):
        ECHEANCE = 'echeance', _('Échéance')
        BUDGET_DEPASSE = 'budget_depasse', _('Budget dépassé')
        TACHE_RETARD = 'tache_retard', _('Tâche en retard')
        NOUVEAU_DOCUMENT = 'nouveau_document', _('Nouveau document')
        RAPPORT_GENERE = 'rapport_genere', _('Rapport généré')
        SITE_MODIFIE = 'site_modifie', _('Site modifié')
    
    # Identification
    nom = models.CharField(_('Nom'), max_length=100)
    description = models.TextField(_('Description'), blank=True)
    type_regle = models.CharField(
        _('Type de règle'),
        max_length=20,
        choices=TypeRegle.choices
    )
    type_notification = models.ForeignKey(
        TypeNotification,
        on_delete=models.CASCADE,
        related_name='regles',
        verbose_name=_('Type de notification')
    )
    
    # Configuration
    conditions = models.JSONField(
        _('Conditions'),
        default=dict,
        help_text=_('Conditions JSON pour déclencher la notification')
    )
    delai_heures = models.PositiveIntegerField(
        _('Délai (heures)'),
        default=24,
        help_text=_('Délai avant envoi de la notification')
    )
    
    # Destinataires
    destinataires_specifiques = models.ManyToManyField(
        User,
        blank=True,
        related_name='notification_rules',
        verbose_name=_('Destinataires spécifiques')
    )
    inclure_createur = models.BooleanField(
        _('Inclure le créateur'),
        default=True,
        help_text=_('Inclure le créateur de l\'objet dans les destinataires')
    )
    inclure_assignes = models.BooleanField(
        _('Inclure les assignés'),
        default=True,
        help_text=_('Inclure les utilisateurs assignés dans les destinataires')
    )
    
    # Statut
    is_active = models.BooleanField(_('Actif'), default=True)
    
    # Métadonnées
    created_at = models.DateTimeField(_('Créé le'), auto_now_add=True)
    updated_at = models.DateTimeField(_('Modifié le'), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='notification_rules_created',
        verbose_name=_('Créé par')
    )
    
    class Meta:
        verbose_name = _('Règle de notification')
        verbose_name_plural = _('Règles de notifications')
        ordering = ['nom']
    
    def __str__(self):
        return f"{self.nom} - {self.get_type_regle_display()}"


class Notification(models.Model):
    """
    Notifications individuelles
    """
    
    class StatutNotification(models.TextChoices):
        EN_ATTENTE = 'en_attente', _('En attente')
        ENVOYE = 'envoye', _('Envoyé')
        ECHEC = 'echec', _('Échec')
        ANNULE = 'annule', _('Annulé')
    
    class PrioriteNotification(models.TextChoices):
        BASSE = 'basse', _('Basse')
        NORMALE = 'normale', _('Normale')
        HAUTE = 'haute', _('Haute')
        CRITIQUE = 'critique', _('Critique')
    
    # Identification
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    titre = models.CharField(_('Titre'), max_length=255)
    message = models.TextField(_('Message'))
    
    # Relations
    type_notification = models.ForeignKey(
        TypeNotification,
        on_delete=models.CASCADE,
        related_name='notifications',
        verbose_name=_('Type')
    )
    regle = models.ForeignKey(
        NotificationRule,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notifications',
        verbose_name=_('Règle')
    )
    destinataire = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='notifications_recues',
        verbose_name=_('Destinataire')
    )
    
    # Objet lié (générique)
    objet_type = models.CharField(_('Type d\'objet'), max_length=50, blank=True)
    objet_id = models.PositiveIntegerField(_('ID objet'), null=True, blank=True)
    objet_url = models.URLField(_('URL objet'), blank=True)
    
    # Configuration
    priorite = models.CharField(
        _('Priorité'),
        max_length=20,
        choices=PrioriteNotification.choices,
        default=PrioriteNotification.NORMALE
    )
    
    # Email
    email_sujet = models.CharField(_('Sujet email'), max_length=255, blank=True)
    email_corps = models.TextField(_('Corps email'), blank=True)
    
    # Statut et dates
    statut = models.CharField(
        _('Statut'),
        max_length=20,
        choices=StatutNotification.choices,
        default=StatutNotification.EN_ATTENTE
    )
    date_programmee = models.DateTimeField(_('Date programmée'))
    date_envoi = models.DateTimeField(_('Date d\'envoi'), null=True, blank=True)
    
    # Résultats
    tentatives_envoi = models.PositiveIntegerField(_('Tentatives d\'envoi'), default=0)
    derniere_erreur = models.TextField(_('Dernière erreur'), blank=True)
    
    # Métadonnées
    donnees_contexte = models.JSONField(
        _('Données contexte'),
        default=dict,
        blank=True,
        help_text=_('Données JSON pour le template')
    )
    
    # Dates
    created_at = models.DateTimeField(_('Créé le'), auto_now_add=True)
    updated_at = models.DateTimeField(_('Modifié le'), auto_now=True)
    
    class Meta:
        verbose_name = _('Notification')
        verbose_name_plural = _('Notifications')
        ordering = ['-date_programmee']
        indexes = [
            models.Index(fields=['statut', 'date_programmee']),
            models.Index(fields=['destinataire', 'statut']),
            models.Index(fields=['type_notification']),
        ]
    
    def __str__(self):
        return f"{self.titre} - {self.destinataire.email}"
    
    def get_absolute_url(self):
        return reverse('notifications:notification_detail', kwargs={'uuid': self.uuid})
    
    @property
    def is_due(self):
        """Vérifie si la notification doit être envoyée"""
        return (
            self.statut == self.StatutNotification.EN_ATTENTE and
            self.date_programmee <= timezone.now()
        )
    
    @property
    def is_expired(self):
        """Vérifie si la notification a expiré (plus de 7 jours)"""
        return (
            self.date_programmee < timezone.now() - timedelta(days=7)
        )
    
    def get_priorite_color(self):
        """Retourne la couleur associée à la priorité"""
        colors = {
            self.PrioriteNotification.BASSE: 'gray',
            self.PrioriteNotification.NORMALE: 'blue',
            self.PrioriteNotification.HAUTE: 'yellow',
            self.PrioriteNotification.CRITIQUE: 'red',
        }
        return colors.get(self.priorite, 'gray')
    
    def get_statut_color(self):
        """Retourne la couleur associée au statut"""
        colors = {
            self.StatutNotification.EN_ATTENTE: 'yellow',
            self.StatutNotification.ENVOYE: 'green',
            self.StatutNotification.ECHEC: 'red',
            self.StatutNotification.ANNULE: 'gray',
        }
        return colors.get(self.statut, 'gray')
    
    def envoyer(self):
        """Envoie la notification par email"""
        try:
            self.tentatives_envoi += 1
            
            # Préparer le contexte pour le template
            context = {
                'notification': self,
                'destinataire': self.destinataire,
                'site_url': settings.SITE_URL if hasattr(settings, 'SITE_URL') else 'http://127.0.0.1:8000',
                **self.donnees_contexte
            }
            
            # Générer le sujet et le corps de l'email
            if not self.email_sujet:
                self.email_sujet = render_to_string(
                    self.type_notification.template_sujet,
                    context
                ).strip()
            
            if not self.email_corps:
                self.email_corps = render_to_string(
                    self.type_notification.template_email,
                    context
                )
            
            # Envoyer l'email
            send_mail(
                subject=self.email_sujet,
                message=self.email_corps,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[self.destinataire.email],
                html_message=self.email_corps,
                fail_silently=False
            )
            
            # Marquer comme envoyé
            self.statut = self.StatutNotification.ENVOYE
            self.date_envoi = timezone.now()
            self.derniere_erreur = ''
            
        except Exception as e:
            # Marquer comme échec
            self.statut = self.StatutNotification.ECHEC
            self.derniere_erreur = str(e)
        
        finally:
            self.save()
        
        return self.statut == self.StatutNotification.ENVOYE

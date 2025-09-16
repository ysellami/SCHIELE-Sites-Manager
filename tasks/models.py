from django.db import models
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from django.core.validators import MinValueValidator, MaxValueValidator
from django.urls import reverse

User = get_user_model()


class TaskCategory(models.Model):
    """
    Catégories de tâches pour organiser le travail
    """
    nom = models.CharField(_('Nom'), max_length=100, unique=True)
    description = models.TextField(_('Description'), blank=True)
    couleur = models.CharField(
        _('Couleur'),
        max_length=7,
        default='#3b82f6',
        help_text=_('Code couleur hexadécimal')
    )
    ordre = models.IntegerField(_('Ordre'), default=0)

    created_at = models.DateTimeField(_('Créé le'), auto_now_add=True)

    class Meta:
        verbose_name = _('Catégorie de tâche')
        verbose_name_plural = _('Catégories de tâches')
        ordering = ['ordre', 'nom']

    def __str__(self):
        return self.nom


class Task(models.Model):
    """
    Modèle pour les tâches du système Kanban
    """

    class Statut(models.TextChoices):
        A_FAIRE = 'a_faire', _('À faire')
        EN_COURS = 'en_cours', _('En cours')
        EN_ATTENTE = 'en_attente', _('En attente')
        TERMINEE = 'terminee', _('Terminée')
        ANNULEE = 'annulee', _('Annulée')

    class Priorite(models.TextChoices):
        BASSE = 'basse', _('Basse')
        NORMALE = 'normale', _('Normale')
        HAUTE = 'haute', _('Haute')
        CRITIQUE = 'critique', _('Critique')

    # Propriétés de compatibilité pour les vues
    STATUT_CHOICES = Statut.choices
    PRIORITE_CHOICES = Priorite.choices

    # Identification
    titre = models.CharField(_('Titre'), max_length=255)
    description = models.TextField(_('Description'), blank=True)

    # Classification
    site = models.ForeignKey(
        'sites.Site',
        on_delete=models.CASCADE,
        related_name='tasks',
        verbose_name=_('Site')
    )
    categorie = models.ForeignKey(
        TaskCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tasks',
        verbose_name=_('Catégorie')
    )

    # Statut et priorité
    statut = models.CharField(
        _('Statut'),
        max_length=20,
        choices=Statut.choices,
        default=Statut.A_FAIRE
    )
    priorite = models.CharField(
        _('Priorité'),
        max_length=20,
        choices=Priorite.choices,
        default=Priorite.NORMALE
    )

    # Assignation
    assignee = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tasks_assigned',
        verbose_name=_('Assigné à')
    )

    # Planning
    date_creation = models.DateTimeField(_('Date de création'), auto_now_add=True)
    date_echeance = models.DateField(_('Date d\'échéance'), null=True, blank=True)
    date_debut = models.DateTimeField(_('Date de début'), null=True, blank=True)
    date_fin = models.DateTimeField(_('Date de fin'), null=True, blank=True)

    # Avancement
    avancement = models.IntegerField(
        _('Avancement (%)'),
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    temps_estime = models.DurationField(_('Temps estimé'), null=True, blank=True)
    temps_passe = models.DurationField(_('Temps passé'), null=True, blank=True)

    # Métadonnées
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='tasks_created',
        verbose_name=_('Créé par')
    )
    updated_at = models.DateTimeField(_('Modifié le'), auto_now=True)
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='tasks_updated',
        verbose_name=_('Modifié par')
    )

    # Position dans le Kanban
    position = models.IntegerField(_('Position'), default=0)

    class Meta:
        verbose_name = _('Tâche')
        verbose_name_plural = _('Tâches')
        ordering = ['position', '-date_creation']
        constraints = [
            models.CheckConstraint(
                check=models.Q(date_fin__gte=models.F('date_debut')) | models.Q(date_fin__isnull=True) | models.Q(date_debut__isnull=True),
                name='task_date_fin_apres_debut'
            ),
        ]

    def __str__(self):
        return f"{self.titre} - {self.site.code_station}"

    def get_absolute_url(self):
        return reverse('tasks:task_detail', kwargs={'pk': self.pk})

    @property
    def is_en_retard(self):
        """Vérifie si la tâche est en retard"""
        from django.utils import timezone
        if self.date_echeance and self.date_echeance < timezone.now().date():
            return self.statut not in [self.Statut.TERMINEE, self.Statut.ANNULEE]
        return False

    @property
    def jours_restants(self):
        """Calcule le nombre de jours restants"""
        if self.date_echeance:
            from django.utils import timezone
            delta = self.date_echeance - timezone.now().date()
            return delta.days
        return None

    def get_statut_color(self):
        """Retourne la couleur associée au statut"""
        colors = {
            self.Statut.A_FAIRE: 'gray',
            self.Statut.EN_COURS: 'blue',
            self.Statut.EN_ATTENTE: 'yellow',
            self.Statut.TERMINEE: 'green',
            self.Statut.ANNULEE: 'red',
        }
        return colors.get(self.statut, 'gray')

    def get_priorite_color(self):
        """Retourne la couleur associée à la priorité"""
        colors = {
            self.Priorite.BASSE: 'green',
            self.Priorite.NORMALE: 'blue',
            self.Priorite.HAUTE: 'orange',
            self.Priorite.CRITIQUE: 'red',
        }
        return colors.get(self.priorite, 'blue')

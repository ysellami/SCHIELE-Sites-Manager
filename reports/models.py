from django.db import models
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from django.urls import reverse
import json

User = get_user_model()


class TypeRapport(models.Model):
    """
    Types de rapports disponibles
    """
    nom = models.CharField(_('Nom'), max_length=100, unique=True)
    description = models.TextField(_('Description'), blank=True)
    template_name = models.CharField(
        _('Template'),
        max_length=100,
        help_text=_('Nom du template Django à utiliser')
    )

    # Configuration
    parametres_defaut = models.JSONField(
        _('Paramètres par défaut'),
        default=dict,
        blank=True,
        help_text=_('Configuration JSON par défaut')
    )

    # Permissions
    roles_autorises = models.JSONField(
        _('Rôles autorisés'),
        default=list,
        help_text=_('Liste des rôles autorisés à générer ce rapport')
    )

    created_at = models.DateTimeField(_('Créé le'), auto_now_add=True)

    class Meta:
        verbose_name = _('Type de rapport')
        verbose_name_plural = _('Types de rapports')
        ordering = ['nom']

    def __str__(self):
        return self.nom


class Rapport(models.Model):
    """
    Rapports générés
    """

    class StatutRapport(models.TextChoices):
        EN_COURS = 'en_cours', _('En cours')
        TERMINE = 'termine', _('Terminé')
        ERREUR = 'erreur', _('Erreur')

    class FormatRapport(models.TextChoices):
        PDF = 'pdf', _('PDF')
        EXCEL = 'excel', _('Excel')
        CSV = 'csv', _('CSV')
        HTML = 'html', _('HTML')

    # Identification
    titre = models.CharField(_('Titre'), max_length=255)
    type_rapport = models.ForeignKey(
        TypeRapport,
        on_delete=models.CASCADE,
        related_name='rapports',
        verbose_name=_('Type de rapport')
    )

    # Configuration
    parametres = models.JSONField(
        _('Paramètres'),
        default=dict,
        help_text=_('Paramètres utilisés pour générer le rapport')
    )
    format_rapport = models.CharField(
        _('Format'),
        max_length=10,
        choices=FormatRapport.choices,
        default=FormatRapport.PDF
    )

    # Filtres appliqués
    sites_inclus = models.ManyToManyField(
        'sites.Site',
        blank=True,
        related_name='rapports',
        verbose_name=_('Sites inclus')
    )
    date_debut = models.DateField(_('Date de début'), null=True, blank=True)
    date_fin = models.DateField(_('Date de fin'), null=True, blank=True)

    # Statut et résultat
    statut = models.CharField(
        _('Statut'),
        max_length=20,
        choices=StatutRapport.choices,
        default=StatutRapport.EN_COURS
    )
    fichier_resultat = models.FileField(
        _('Fichier résultat'),
        upload_to='rapports/',
        null=True,
        blank=True
    )
    message_erreur = models.TextField(_('Message d\'erreur'), blank=True)

    # Métadonnées
    date_generation = models.DateTimeField(_('Date de génération'), auto_now_add=True)
    date_completion = models.DateTimeField(_('Date de completion'), null=True, blank=True)
    generated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='rapports_generated',
        verbose_name=_('Généré par')
    )

    # Statistiques
    nombre_enregistrements = models.IntegerField(_('Nombre d\'enregistrements'), default=0)
    taille_fichier = models.BigIntegerField(_('Taille fichier (bytes)'), default=0)

    class Meta:
        verbose_name = _('Rapport')
        verbose_name_plural = _('Rapports')
        ordering = ['-date_generation']

    def __str__(self):
        return f"{self.titre} - {self.date_generation.strftime('%d/%m/%Y %H:%M')}"

    def get_absolute_url(self):
        return reverse('reports:rapport_detail', kwargs={'pk': self.pk})

    @property
    def duree_generation(self):
        """Calcule la durée de génération"""
        if self.date_completion:
            return self.date_completion - self.date_generation
        return None

    @property
    def taille_lisible(self):
        """Retourne la taille du fichier dans un format lisible"""
        if self.taille_fichier:
            taille = self.taille_fichier
            for unit in ['B', 'KB', 'MB', 'GB']:
                if taille < 1024.0:
                    return f"{taille:.1f} {unit}"
                taille /= 1024.0
            return f"{taille:.1f} TB"
        return '0 B'

    def get_statut_color(self):
        """Retourne la couleur associée au statut"""
        colors = {
            self.StatutRapport.EN_COURS: 'blue',
            self.StatutRapport.TERMINE: 'green',
            self.StatutRapport.ERREUR: 'red',
        }
        return colors.get(self.statut, 'gray')

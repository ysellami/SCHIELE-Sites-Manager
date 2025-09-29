from django.db import models
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from django.urls import reverse
from django.core.validators import FileExtensionValidator
import json
import uuid

User = get_user_model()


class FormatImportExport(models.Model):
    """
    Formats supportés pour l'import/export
    """

    class TypeFormat(models.TextChoices):
        EXCEL = 'excel', _('Excel (.xlsx)')
        CSV = 'csv', _('CSV')
        JSON = 'json', _('JSON')
        KML = 'kml', _('KML')
        SHAPEFILE = 'shapefile', _('Shapefile')

    nom = models.CharField(_('Nom'), max_length=100, unique=True)
    type_format = models.CharField(
        _('Type'),
        max_length=20,
        choices=TypeFormat.choices
    )
    extension = models.CharField(_('Extension'), max_length=10)
    mime_type = models.CharField(_('Type MIME'), max_length=100)

    # Configuration
    supports_import = models.BooleanField(_('Support import'), default=True)
    supports_export = models.BooleanField(_('Support export'), default=True)

    # Mapping des champs
    mapping_config = models.JSONField(
        _('Configuration mapping'),
        default=dict,
        blank=True,
        help_text=_('Configuration JSON pour le mapping des champs')
    )

    created_at = models.DateTimeField(_('Créé le'), auto_now_add=True)

    class Meta:
        verbose_name = _('Format import/export')
        verbose_name_plural = _('Formats import/export')
        ordering = ['nom']

    def __str__(self):
        return f"{self.nom} ({self.extension})"


# Modèle ImportJob supprimé - remplacé par ImportExportSession


# Modèle ExportJob supprimé - remplacé par ImportExportSession


# Modèle SiteImportMapping supprimé - remplacé par ImportExportSession


# Modèle SiteImportSession supprimé - remplacé par ImportExportSession


class ImportExportSession(models.Model):
    """
    Table unifiée pour les opérations d'import et export
    Remplace ImportJob, ExportJob et SiteImportSession
    """

    class TypeOperation(models.TextChoices):
        IMPORT = 'import', _('Import')
        EXPORT = 'export', _('Export')

    class TypeDonnees(models.TextChoices):
        SITES = 'sites', _('Sites')
        TASKS = 'tasks', _('Tâches')
        FACTURES = 'factures', _('Factures')
        DOCUMENTS = 'documents', _('Documents')
        UTILISATEURS = 'utilisateurs', _('Utilisateurs')
        RAPPORTS = 'rapports', _('Rapports')
        KML = 'kml', _('Données KML')

    class StatutOperation(models.TextChoices):
        INITIALISE = 'initialise', _('Initialisé')
        EN_ATTENTE = 'en_attente', _('En attente')
        ANALYSE = 'analyse', _('Analyse en cours')
        VALIDATION = 'validation', _('Validation')
        EN_COURS = 'en_cours', _('En cours')
        TERMINE = 'termine', _('Terminé')
        ERREUR = 'erreur', _('Erreur')
        ANNULE = 'annule', _('Annulé')

    # Champs communs
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    nom = models.CharField(_('Nom'), max_length=255)
    description = models.TextField(_('Description'), blank=True)

    # Type d'opération
    type_operation = models.CharField(
        _('Type d\'opération'),
        max_length=10,
        choices=TypeOperation.choices
    )
    type_donnees = models.CharField(
        _('Type de données'),
        max_length=20,
        choices=TypeDonnees.choices
    )

    # Statut et progression
    statut = models.CharField(
        _('Statut'),
        max_length=20,
        choices=StatutOperation.choices,
        default=StatutOperation.INITIALISE
    )
    progression = models.IntegerField(_('Progression (%)'), default=0)

    # Fichiers
    fichier_source = models.FileField(
        _('Fichier source'),
        upload_to='operations/',
        null=True,
        blank=True
    )
    fichier_resultat = models.FileField(
        _('Fichier résultat'),
        upload_to='operations/results/',
        null=True,
        blank=True
    )
    fichier_erreurs = models.FileField(
        _('Fichier erreurs'),
        upload_to='operations/errors/',
        null=True,
        blank=True
    )

    # Statistiques
    nb_lignes_total = models.IntegerField(_('Lignes totales'), default=0)
    nb_lignes_traitees = models.IntegerField(_('Lignes traitées'), default=0)
    nb_lignes_importees = models.IntegerField(_('Lignes importées'), default=0)
    nb_erreurs = models.IntegerField(_('Nombre erreurs'), default=0)
    nb_avertissements = models.IntegerField(_('Nombre avertissements'), default=0)

    # Rapports et logs
    rapport_analyse = models.JSONField(_('Rapport analyse'), default=dict, blank=True)
    rapport_validation = models.JSONField(_('Rapport validation'), default=dict, blank=True)
    rapport_execution = models.JSONField(_('Rapport exécution'), default=dict, blank=True)
    log_operation = models.TextField(_('Log opération'), blank=True)
    message_erreur = models.TextField(_('Message erreur'), blank=True)

    # Configuration spécifique
    parametres = models.JSONField(_('Paramètres'), default=dict, blank=True)
    filtres = models.JSONField(_('Filtres'), default=dict, blank=True)

    # Relations
    sites_inclus = models.ManyToManyField(
        'sites.Site',
        blank=True,
        related_name='operations',
        verbose_name=_('Sites inclus')
    )

    # Dates
    date_creation = models.DateTimeField(_('Date création'), auto_now_add=True)
    date_debut = models.DateTimeField(_('Date début'), null=True, blank=True)
    date_fin = models.DateTimeField(_('Date fin'), null=True, blank=True)
    date_expiration = models.DateTimeField(_('Date expiration'), null=True, blank=True)

    # Utilisateur
    utilisateur = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='operations_import_export',
        verbose_name=_('Utilisateur')
    )

    # Métadonnées de migration
    ancien_id = models.IntegerField(_('Ancien ID'), null=True, blank=True)
    ancien_type = models.CharField(_('Ancien type'), max_length=50, blank=True)

    class Meta:
        verbose_name = _('Opération Import/Export')
        verbose_name_plural = _('Opérations Import/Export')
        ordering = ['-date_creation']
        indexes = [
            models.Index(fields=['type_operation', 'statut']),
            models.Index(fields=['utilisateur', 'type_operation']),
            models.Index(fields=['date_creation']),
            models.Index(fields=['statut', 'date_creation']),
        ]

    def __str__(self):
        return f"{self.get_type_operation_display()} {self.nom} - {self.get_statut_display()}"

    def get_absolute_url(self):
        """URL de détail de l'opération"""
        if self.type_operation == self.TypeOperation.IMPORT:
            return reverse('import_export:operation_detail', kwargs={'pk': self.pk})
        else:
            return reverse('import_export:operation_detail', kwargs={'pk': self.pk})

    @property
    def duree_execution(self):
        """Durée d'exécution de l'opération"""
        if self.date_debut and self.date_fin:
            return self.date_fin - self.date_debut
        return None

    @property
    def taux_reussite(self):
        """Taux de réussite de l'opération"""
        if self.nb_lignes_total > 0:
            return (self.nb_lignes_importees / self.nb_lignes_total) * 100
        return 0

    @property
    def status_color(self):
        """Couleur du statut pour l'affichage"""
        colors = {
            self.StatutOperation.INITIALISE: 'blue',
            self.StatutOperation.EN_ATTENTE: 'orange',
            self.StatutOperation.ANALYSE: 'yellow',
            self.StatutOperation.VALIDATION: 'purple',
            self.StatutOperation.EN_COURS: 'blue',
            self.StatutOperation.TERMINE: 'green',
            self.StatutOperation.ERREUR: 'red',
            self.StatutOperation.ANNULE: 'gray',
        }
        return colors.get(self.statut, 'gray')

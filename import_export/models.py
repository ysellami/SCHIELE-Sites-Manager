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


class ImportJob(models.Model):
    """
    Tâches d'import de données
    """

    class StatutImport(models.TextChoices):
        EN_ATTENTE = 'en_attente', _('En attente')
        EN_COURS = 'en_cours', _('En cours')
        TERMINE = 'termine', _('Terminé')
        ERREUR = 'erreur', _('Erreur')
        ANNULE = 'annule', _('Annulé')

    class TypeDonnees(models.TextChoices):
        SITES = 'sites', _('Sites')
        TASKS = 'tasks', _('Tâches')
        FACTURES = 'factures', _('Factures')
        DOCUMENTS = 'documents', _('Documents')
        UTILISATEURS = 'utilisateurs', _('Utilisateurs')

    # Identification
    nom = models.CharField(_('Nom'), max_length=255)
    description = models.TextField(_('Description'), blank=True)

    # Configuration
    type_donnees = models.CharField(
        _('Type de données'),
        max_length=20,
        choices=TypeDonnees.choices
    )
    format_import = models.ForeignKey(
        FormatImportExport,
        on_delete=models.CASCADE,
        related_name='imports',
        verbose_name=_('Format')
    )

    # Fichier source
    fichier_source = models.FileField(
        _('Fichier source'),
        upload_to='imports/',
        help_text=_('Fichier à importer')
    )
    taille_fichier = models.BigIntegerField(_('Taille (bytes)'), default=0)

    # Statut et progression
    statut = models.CharField(
        _('Statut'),
        max_length=20,
        choices=StatutImport.choices,
        default=StatutImport.EN_ATTENTE
    )
    progression = models.IntegerField(_('Progression (%)'), default=0)

    # Résultats
    nombre_lignes_total = models.IntegerField(_('Nombre de lignes total'), default=0)
    nombre_lignes_traitees = models.IntegerField(_('Lignes traitées'), default=0)
    nombre_lignes_importees = models.IntegerField(_('Lignes importées'), default=0)
    nombre_erreurs = models.IntegerField(_('Nombre d\'erreurs'), default=0)

    # Messages et logs
    message_erreur = models.TextField(_('Message d\'erreur'), blank=True)
    log_import = models.TextField(_('Log d\'import'), blank=True)
    fichier_erreurs = models.FileField(
        _('Fichier des erreurs'),
        upload_to='imports/errors/',
        null=True,
        blank=True
    )

    # Dates
    date_creation = models.DateTimeField(_('Date de création'), auto_now_add=True)
    date_debut = models.DateTimeField(_('Date de début'), null=True, blank=True)
    date_fin = models.DateTimeField(_('Date de fin'), null=True, blank=True)

    # Métadonnées
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='imports_created',
        verbose_name=_('Créé par')
    )

    class Meta:
        verbose_name = _('Import')
        verbose_name_plural = _('Imports')
        ordering = ['-date_creation']

    def __str__(self):
        return f"Import {self.nom} - {self.get_statut_display()}"

    def get_absolute_url(self):
        return reverse('import_export:import_detail', kwargs={'pk': self.pk})

    def save(self, *args, **kwargs):
        if self.fichier_source:
            self.taille_fichier = self.fichier_source.size
        super().save(*args, **kwargs)

    @property
    def duree_traitement(self):
        """Calcule la durée de traitement"""
        if self.date_debut and self.date_fin:
            return self.date_fin - self.date_debut
        return None

    @property
    def taux_reussite(self):
        """Calcule le taux de réussite"""
        if self.nombre_lignes_total > 0:
            return (self.nombre_lignes_importees / self.nombre_lignes_total) * 100
        return 0

    @property
    def taux_erreur(self):
        """Calcule le taux d'erreur"""
        if self.nombre_lignes_total > 0:
            return (self.nombre_erreurs / self.nombre_lignes_total) * 100
        return 0

    def get_statut_color(self):
        """Retourne la couleur associée au statut"""
        colors = {
            self.StatutImport.EN_ATTENTE: 'gray',
            self.StatutImport.EN_COURS: 'blue',
            self.StatutImport.TERMINE: 'green',
            self.StatutImport.ERREUR: 'red',
            self.StatutImport.ANNULE: 'yellow',
        }
        return colors.get(self.statut, 'gray')


class ExportJob(models.Model):
    """
    Tâches d'export de données
    """

    class StatutExport(models.TextChoices):
        EN_ATTENTE = 'en_attente', _('En attente')
        EN_COURS = 'en_cours', _('En cours')
        TERMINE = 'termine', _('Terminé')
        ERREUR = 'erreur', _('Erreur')
        ANNULE = 'annule', _('Annulé')

    class TypeDonnees(models.TextChoices):
        SITES = 'sites', _('Sites')
        TASKS = 'tasks', _('Tâches')
        FACTURES = 'factures', _('Factures')
        DOCUMENTS = 'documents', _('Documents')
        RAPPORTS = 'rapports', _('Rapports')
        KML = 'kml', _('Données KML')

    # Identification
    nom = models.CharField(_('Nom'), max_length=255)
    description = models.TextField(_('Description'), blank=True)

    # Configuration
    type_donnees = models.CharField(
        _('Type de données'),
        max_length=20,
        choices=TypeDonnees.choices
    )
    format_export = models.ForeignKey(
        FormatImportExport,
        on_delete=models.CASCADE,
        related_name='exports',
        verbose_name=_('Format')
    )

    # Filtres
    filtres = models.JSONField(
        _('Filtres appliqués'),
        default=dict,
        blank=True,
        help_text=_('Filtres JSON appliqués aux données')
    )
    sites_inclus = models.ManyToManyField(
        'sites.Site',
        blank=True,
        related_name='exports',
        verbose_name=_('Sites inclus')
    )
    date_debut = models.DateField(_('Date de début'), null=True, blank=True)
    date_fin = models.DateField(_('Date de fin'), null=True, blank=True)

    # Statut et progression
    statut = models.CharField(
        _('Statut'),
        max_length=20,
        choices=StatutExport.choices,
        default=StatutExport.EN_ATTENTE
    )
    progression = models.IntegerField(_('Progression (%)'), default=0)

    # Résultats
    fichier_resultat = models.FileField(
        _('Fichier résultat'),
        upload_to='exports/',
        null=True,
        blank=True
    )
    taille_fichier = models.BigIntegerField(_('Taille (bytes)'), default=0)
    nombre_enregistrements = models.IntegerField(_('Nombre d\'enregistrements'), default=0)

    # Messages et logs
    message_erreur = models.TextField(_('Message d\'erreur'), blank=True)
    log_export = models.TextField(_('Log d\'export'), blank=True)

    # Dates
    date_creation = models.DateTimeField(_('Date de création'), auto_now_add=True)
    date_debut_traitement = models.DateTimeField(_('Date de début'), null=True, blank=True)
    date_fin_traitement = models.DateTimeField(_('Date de fin'), null=True, blank=True)
    date_expiration = models.DateTimeField(_('Date d\'expiration'), null=True, blank=True)

    # Métadonnées
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='exports_created',
        verbose_name=_('Créé par')
    )

    class Meta:
        verbose_name = _('Export')
        verbose_name_plural = _('Exports')
        ordering = ['-date_creation']

    def __str__(self):
        return f"Export {self.nom} - {self.get_statut_display()}"

    def get_absolute_url(self):
        return reverse('import_export:export_detail', kwargs={'pk': self.pk})

    @property
    def duree_traitement(self):
        """Calcule la durée de traitement"""
        if self.date_debut_traitement and self.date_fin_traitement:
            return self.date_fin_traitement - self.date_debut_traitement
        return None

    @property
    def is_expired(self):
        """Vérifie si l'export a expiré"""
        from django.utils import timezone
        if self.date_expiration:
            return timezone.now() > self.date_expiration
        return False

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
            self.StatutExport.EN_ATTENTE: 'gray',
            self.StatutExport.EN_COURS: 'blue',
            self.StatutExport.TERMINE: 'green',
            self.StatutExport.ERREUR: 'red',
            self.StatutExport.ANNULE: 'yellow',
        }
        return colors.get(self.statut, 'gray')


class SiteImportMapping(models.Model):
    """
    Mapping des colonnes Excel vers les champs du modèle Site
    """

    # Colonnes Excel identifiées dans le fichier
    nom_colonne_excel = models.CharField(_('Colonne Excel'), max_length=200, unique=True)
    nom_champ_site = models.CharField(_('Champ Site'), max_length=100)

    # Configuration
    obligatoire = models.BooleanField(_('Obligatoire'), default=False)
    type_donnee = models.CharField(_('Type de donnée'), max_length=50, default='string')
    format_date = models.CharField(_('Format date'), max_length=50, blank=True)
    valeur_defaut = models.CharField(_('Valeur par défaut'), max_length=200, blank=True)

    # Transformation
    transformation_code = models.TextField(
        _('Code de transformation'),
        blank=True,
        help_text=_('Code Python pour transformer la valeur (optionnel)')
    )

    # Validation
    regex_validation = models.CharField(_('Regex validation'), max_length=500, blank=True)
    valeurs_autorisees = models.JSONField(
        _('Valeurs autorisées'),
        default=list,
        blank=True,
        help_text=_('Liste des valeurs autorisées (optionnel)')
    )

    # Métadonnées
    actif = models.BooleanField(_('Actif'), default=True)
    date_creation = models.DateTimeField(_('Date création'), auto_now_add=True)
    date_modification = models.DateTimeField(_('Date modification'), auto_now=True)

    class Meta:
        verbose_name = _('Mapping Site')
        verbose_name_plural = _('Mappings Sites')
        ordering = ['nom_colonne_excel']

    def __str__(self):
        return f"{self.nom_colonne_excel} → {self.nom_champ_site}"


class SiteImportSession(models.Model):
    """
    Session d'import de sites avec suivi détaillé
    """

    class StatutSession(models.TextChoices):
        INITIALISE = 'initialise', _('Initialisé')
        ANALYSE = 'analyse', _('Analyse en cours')
        VALIDATION = 'validation', _('Validation')
        IMPORT = 'import', _('Import en cours')
        TERMINE = 'termine', _('Terminé')
        ERREUR = 'erreur', _('Erreur')
        ANNULE = 'annule', _('Annulé')

    # Identification
    nom = models.CharField(_('Nom de session'), max_length=255)
    description = models.TextField(_('Description'), blank=True)

    # Fichier source
    fichier_excel = models.FileField(
        _('Fichier Excel'),
        upload_to='imports/sites/',
        validators=[FileExtensionValidator(allowed_extensions=['xlsx', 'xls'])]
    )
    nom_feuille = models.CharField(_('Nom de la feuille'), max_length=100, default='template_import_sites')

    # Statut et progression
    statut = models.CharField(
        _('Statut'),
        max_length=20,
        choices=StatutSession.choices,
        default=StatutSession.INITIALISE
    )
    progression = models.IntegerField(_('Progression (%)'), default=0)

    # Statistiques
    nb_lignes_total = models.IntegerField(_('Lignes totales'), default=0)
    nb_lignes_analysees = models.IntegerField(_('Lignes analysées'), default=0)
    nb_lignes_valides = models.IntegerField(_('Lignes valides'), default=0)
    nb_lignes_importees = models.IntegerField(_('Lignes importées'), default=0)
    nb_erreurs = models.IntegerField(_('Nombre erreurs'), default=0)
    nb_avertissements = models.IntegerField(_('Nombre avertissements'), default=0)

    # Résultats
    rapport_analyse = models.JSONField(_('Rapport analyse'), default=dict, blank=True)
    rapport_validation = models.JSONField(_('Rapport validation'), default=dict, blank=True)
    rapport_import = models.JSONField(_('Rapport import'), default=dict, blank=True)

    # Fichiers générés
    fichier_erreurs = models.FileField(
        _('Fichier erreurs'),
        upload_to='imports/sites/errors/',
        null=True,
        blank=True
    )
    fichier_rapport = models.FileField(
        _('Rapport détaillé'),
        upload_to='imports/sites/reports/',
        null=True,
        blank=True
    )

    # Paramètres
    ignorer_doublons = models.BooleanField(_('Ignorer doublons'), default=True)
    mettre_a_jour_existants = models.BooleanField(_('Mettre à jour existants'), default=False)
    valider_coordonnees = models.BooleanField(_('Valider coordonnées'), default=True)

    # Dates
    date_creation = models.DateTimeField(_('Date création'), auto_now_add=True)
    date_debut = models.DateTimeField(_('Date début'), null=True, blank=True)
    date_fin = models.DateTimeField(_('Date fin'), null=True, blank=True)

    # Utilisateur
    utilisateur = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='sessions_import_sites',
        verbose_name=_('Utilisateur')
    )

    class Meta:
        verbose_name = _('Session Import Sites')
        verbose_name_plural = _('Sessions Import Sites')
        ordering = ['-date_creation']

    def __str__(self):
        return f"Import Sites: {self.nom} - {self.get_statut_display()}"

    @property
    def duree_execution(self):
        """Calcule la durée d'exécution"""
        if self.date_debut and self.date_fin:
            return self.date_fin - self.date_debut
        return None

    @property
    def taux_reussite(self):
        """Calcule le taux de réussite"""
        if self.nb_lignes_total > 0:
            return round((self.nb_lignes_importees / self.nb_lignes_total) * 100, 2)
        return 0

    @property
    def taux_erreur(self):
        """Calcule le taux d'erreur"""
        if self.nb_lignes_total > 0:
            return round((self.nb_erreurs / self.nb_lignes_total) * 100, 2)
        return 0

    def get_statut_color(self):
        """Retourne la couleur du statut"""
        colors = {
            self.StatutSession.INITIALISE: 'gray',
            self.StatutSession.ANALYSE: 'blue',
            self.StatutSession.VALIDATION: 'yellow',
            self.StatutSession.IMPORT: 'blue',
            self.StatutSession.TERMINE: 'green',
            self.StatutSession.ERREUR: 'red',
            self.StatutSession.ANNULE: 'orange',
        }
        return colors.get(self.statut, 'gray')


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

from django.db import models
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from django.urls import reverse
from django.core.validators import FileExtensionValidator
from django.utils import timezone
import uuid
import os
import mimetypes

User = get_user_model()


def document_upload_path(instance, filename):
    """Génère le chemin de stockage des documents"""
    return f"documents/{instance.site.code_site}/{instance.type_document}/{filename}"


class CategorieDocument(models.Model):
    """
    Catégories de documents
    """

    # Identification
    nom = models.CharField(_('Nom'), max_length=100, unique=True)
    description = models.TextField(_('Description'), blank=True)
    couleur = models.CharField(
        _('Couleur'),
        max_length=7,
        default='#6B7280',
        help_text=_('Code couleur hexadécimal (ex: #FF5733)')
    )
    icone = models.CharField(
        _('Icône'),
        max_length=50,
        default='fas fa-file',
        help_text=_('Classe CSS de l\'icône FontAwesome')
    )

    # Configuration
    extensions_autorisees = models.JSONField(
        _('Extensions autorisées'),
        default=list,
        blank=True,
        help_text=_('Liste des extensions de fichiers autorisées (ex: ["pdf", "docx"])')
    )
    taille_max_mb = models.PositiveIntegerField(
        _('Taille max (MB)'),
        default=10,
        help_text=_('Taille maximale des fichiers en mégaoctets')
    )

    # Permissions
    acces_public = models.BooleanField(
        _('Accès public'),
        default=False,
        help_text=_('Si coché, tous les utilisateurs peuvent voir les documents de cette catégorie')
    )
    roles_autorises = models.JSONField(
        _('Rôles autorisés'),
        default=list,
        blank=True,
        help_text=_('Liste des rôles autorisés à accéder à cette catégorie')
    )

    # Métadonnées
    ordre = models.PositiveIntegerField(_('Ordre'), default=0)
    is_active = models.BooleanField(_('Actif'), default=True)
    created_at = models.DateTimeField(_('Créé le'), auto_now_add=True)
    updated_at = models.DateTimeField(_('Modifié le'), auto_now=True)

    class Meta:
        verbose_name = _('Catégorie de document')
        verbose_name_plural = _('Catégories de documents')
        ordering = ['ordre', 'nom']

    def __str__(self):
        return self.nom

    def get_absolute_url(self):
        return reverse('docs:category_detail', kwargs={'pk': self.pk})

    @property
    def nb_documents(self):
        """Nombre de documents dans cette catégorie"""
        return self.documents.filter(is_active=True).count()


class Tag(models.Model):
    """
    Tags pour les documents
    """

    nom = models.CharField(_('Nom'), max_length=50, unique=True)
    couleur = models.CharField(
        _('Couleur'),
        max_length=7,
        default='#3B82F6',
        help_text=_('Code couleur hexadécimal')
    )
    description = models.TextField(_('Description'), blank=True)

    # Métadonnées
    created_at = models.DateTimeField(_('Créé le'), auto_now_add=True)

    class Meta:
        verbose_name = _('Tag')
        verbose_name_plural = _('Tags')
        ordering = ['nom']

    def __str__(self):
        return self.nom

    @property
    def nb_documents(self):
        """Nombre de documents avec ce tag"""
        return self.documents.filter(is_active=True).count()


class TypeDocument(models.Model):
    """
    Types de documents pour classification (conservé pour compatibilité)
    """
    nom = models.CharField(_('Nom'), max_length=100, unique=True)
    description = models.TextField(_('Description'), blank=True)
    icone = models.CharField(
        _('Icône FontAwesome'),
        max_length=50,
        default='fas fa-file',
        help_text=_('Classe CSS FontAwesome')
    )
    couleur = models.CharField(
        _('Couleur'),
        max_length=7,
        default='#3b82f6',
        help_text=_('Code couleur hexadécimal')
    )

    created_at = models.DateTimeField(_('Créé le'), auto_now_add=True)

    class Meta:
        verbose_name = _('Type de document')
        verbose_name_plural = _('Types de documents')
        ordering = ['nom']

    def __str__(self):
        return self.nom


class Document(models.Model):
    """
    Documents du système
    """

    class StatutDocument(models.TextChoices):
        BROUILLON = 'brouillon', _('Brouillon')
        PUBLIE = 'publie', _('Publié')
        ARCHIVE = 'archive', _('Archivé')
        SUPPRIME = 'supprime', _('Supprimé')

    class TypeDocumentChoices(models.TextChoices):
        RAPPORT = 'rapport', _('Rapport')
        PROCEDURE = 'procedure', _('Procédure')
        PLAN = 'plan', _('Plan/Schéma')
        PHOTO = 'photo', _('Photo')
        CONTRAT = 'contrat', _('Contrat')
        FACTURE = 'facture', _('Facture')
        AUTRE = 'autre', _('Autre')

    # Identification
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    titre = models.CharField(_('Titre'), max_length=255)
    description = models.TextField(_('Description'), blank=True)

    # Classification
    categorie = models.ForeignKey(
        CategorieDocument,
        on_delete=models.CASCADE,
        related_name='documents',
        verbose_name=_('Catégorie')
    )
    type_document_choice = models.CharField(
        _('Type de document'),
        max_length=20,
        choices=TypeDocumentChoices.choices,
        default=TypeDocumentChoices.AUTRE
    )
    type_document = models.ForeignKey(
        TypeDocument,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='documents',
        verbose_name=_('Type de document (legacy)')
    )
    tags = models.ManyToManyField(
        Tag,
        blank=True,
        related_name='documents',
        verbose_name=_('Tags')
    )

    # Fichier
    fichier = models.FileField(
        _('Fichier'),
        upload_to='documents/%Y/%m/',
        validators=[FileExtensionValidator(allowed_extensions=[
            'pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx',
            'jpg', 'jpeg', 'png', 'gif', 'bmp', 'tiff',
            'txt', 'csv', 'json', 'xml',
            'zip', 'rar', '7z',
            'dwg', 'dxf', 'kml'
        ])]
    )
    nom_fichier_original = models.CharField(_('Nom original'), max_length=255, blank=True)
    taille_fichier = models.BigIntegerField(_('Taille (bytes)'), default=0)
    type_mime = models.CharField(_('Type MIME'), max_length=100, blank=True)

    # Métadonnées du fichier
    checksum = models.CharField(_('Checksum'), max_length=64, blank=True)
    version = models.PositiveIntegerField(_('Version'), default=1)

    # Relations
    site = models.ForeignKey(
        'sites.Site',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='documents',
        verbose_name=_('Site associé')
    )
    task = models.ForeignKey(
        'tasks.Task',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='documents',
        verbose_name=_('Tâche associée')
    )

    # Statut et permissions
    statut = models.CharField(
        _('Statut'),
        max_length=20,
        choices=StatutDocument.choices,
        default=StatutDocument.BROUILLON
    )
    is_public = models.BooleanField(
        _('Public'),
        default=False,
        help_text=_('Si coché, le document est visible par tous les utilisateurs autorisés')
    )
    is_active = models.BooleanField(_('Actif'), default=True)

    # Dates
    date_publication = models.DateTimeField(_('Date de publication'), null=True, blank=True)
    date_expiration = models.DateTimeField(_('Date d\'expiration'), null=True, blank=True)
    date_creation = models.DateTimeField(_('Date de création'), auto_now_add=True)
    date_modification = models.DateTimeField(_('Date de modification'), auto_now=True)
    date_validation = models.DateTimeField(_('Date de validation'), null=True, blank=True)

    # Métadonnées
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='documents_created',
        verbose_name=_('Créé par')
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='documents_updated',
        verbose_name=_('Modifié par')
    )
    validated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='documents_validated',
        verbose_name=_('Validé par')
    )

    # Contrôle d'accès (conservé pour compatibilité)
    is_public_legacy = models.BooleanField(_('Public (legacy)'), default=False)

    class Meta:
        verbose_name = _('Document')
        verbose_name_plural = _('Documents')
        ordering = ['-date_creation']
        indexes = [
            models.Index(fields=['statut', 'is_active']),
            models.Index(fields=['categorie', 'type_document_choice']),
            models.Index(fields=['site']),
            models.Index(fields=['date_creation']),
        ]

    def __str__(self):
        return self.titre

    def get_absolute_url(self):
        return reverse('docs:document_detail', kwargs={'uuid': self.uuid})

    def save(self, *args, **kwargs):
        if self.fichier:
            # Sauvegarder le nom original
            if not self.nom_fichier_original:
                self.nom_fichier_original = self.fichier.name

            # Calculer la taille
            self.taille_fichier = self.fichier.size

            # Déterminer le type MIME
            self.type_mime, _ = mimetypes.guess_type(self.fichier.name)
            if not self.type_mime:
                self.type_mime = 'application/octet-stream'

        # Définir la date de publication si le statut passe à publié
        if self.statut == self.StatutDocument.PUBLIE and not self.date_publication:
            self.date_publication = timezone.now()

        super().save(*args, **kwargs)

    @property
    def nom_fichier(self):
        """Retourne le nom du fichier sans le chemin"""
        if self.fichier:
            return os.path.basename(self.fichier.name)
        return ''

    @property
    def extension(self):
        """Extension du fichier"""
        if self.fichier:
            return os.path.splitext(self.fichier.name)[1].lower().lstrip('.')
        return ''

    @property
    def extension_fichier(self):
        """Retourne l'extension du fichier (legacy)"""
        return f".{self.extension}" if self.extension else ''

    @property
    def taille_lisible(self):
        """Taille du fichier dans un format lisible"""
        if self.taille_fichier:
            taille = self.taille_fichier
            for unit in ['B', 'KB', 'MB', 'GB']:
                if taille < 1024.0:
                    return f"{taille:.1f} {unit}"
                taille /= 1024.0
            return f"{taille:.1f} TB"
        return '0 B'

    @property
    def is_image(self):
        """Vérifie si le document est une image"""
        return self.type_mime and self.type_mime.startswith('image/')

    @property
    def is_pdf(self):
        """Vérifie si le document est un PDF"""
        return self.type_mime == 'application/pdf'

    @property
    def is_office(self):
        """Vérifie si le document est un fichier Office"""
        office_types = [
            'application/msword',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'application/vnd.ms-excel',
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'application/vnd.ms-powerpoint',
            'application/vnd.openxmlformats-officedocument.presentationml.presentation',
        ]
        return self.type_mime in office_types

    @property
    def can_preview(self):
        """Vérifie si le document peut être prévisualisé"""
        return self.is_image or self.is_pdf

    def get_icon_class(self):
        """Retourne la classe CSS de l'icône selon le type de fichier"""
        if self.is_image:
            return 'fas fa-image text-green-600'
        elif self.is_pdf:
            return 'fas fa-file-pdf text-red-600'
        elif self.is_office:
            if 'word' in self.type_mime:
                return 'fas fa-file-word text-blue-600'
            elif 'excel' in self.type_mime or 'sheet' in self.type_mime:
                return 'fas fa-file-excel text-green-600'
            elif 'powerpoint' in self.type_mime or 'presentation' in self.type_mime:
                return 'fas fa-file-powerpoint text-orange-600'
        elif self.extension in ['txt', 'csv']:
            return 'fas fa-file-alt text-gray-600'
        elif self.extension in ['zip', 'rar', '7z']:
            return 'fas fa-file-archive text-purple-600'
        else:
            return 'fas fa-file text-gray-600'

    def get_statut_color(self):
        """Retourne la couleur associée au statut"""
        colors = {
            self.StatutDocument.BROUILLON: 'gray',
            self.StatutDocument.PUBLIE: 'green',
            self.StatutDocument.ARCHIVE: 'yellow',
            self.StatutDocument.SUPPRIME: 'red',
        }
        return colors.get(self.statut, 'gray')

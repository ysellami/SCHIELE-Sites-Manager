from django.db import models
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from django.core.validators import MinValueValidator, MaxValueValidator

User = get_user_model()


class CoucheCartographique(models.Model):
    """
    Couches cartographiques pour l'affichage sur la carte
    """

    class TypeCouche(models.TextChoices):
        SITES = 'sites', _('Sites')
        REGIONS = 'regions', _('Régions')
        PROVINCES = 'provinces', _('Provinces')
        COMMUNES = 'communes', _('Communes')
        INFRASTRUCTURE = 'infrastructure', _('Infrastructure')
        PERSONNALISEE = 'personnalisee', _('Personnalisée')

    # Identification
    nom = models.CharField(_('Nom'), max_length=100)
    description = models.TextField(_('Description'), blank=True)
    type_couche = models.CharField(
        _('Type de couche'),
        max_length=20,
        choices=TypeCouche.choices,
        default=TypeCouche.SITES
    )

    # Configuration d'affichage
    couleur = models.CharField(
        _('Couleur'),
        max_length=7,
        default='#3b82f6',
        help_text=_('Code couleur hexadécimal')
    )
    icone = models.CharField(
        _('Icône'),
        max_length=50,
        default='fas fa-map-marker-alt',
        help_text=_('Classe CSS FontAwesome')
    )
    opacite = models.DecimalField(
        _('Opacité'),
        max_digits=3,
        decimal_places=2,
        default=1.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)]
    )

    # Visibilité
    is_visible = models.BooleanField(_('Visible par défaut'), default=True)
    zoom_min = models.IntegerField(_('Zoom minimum'), default=1)
    zoom_max = models.IntegerField(_('Zoom maximum'), default=18)

    # Données
    source_donnees = models.TextField(_('Source des données'), blank=True)
    url_service = models.URLField(_('URL du service'), blank=True)

    # Métadonnées
    created_at = models.DateTimeField(_('Créé le'), auto_now_add=True)
    updated_at = models.DateTimeField(_('Modifié le'), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='couches_created',
        verbose_name=_('Créé par')
    )

    class Meta:
        verbose_name = _('Couche cartographique')
        verbose_name_plural = _('Couches cartographiques')
        ordering = ['nom']

    def __str__(self):
        return self.nom


class MarqueurPersonnalise(models.Model):
    """
    Marqueurs personnalisés sur la carte
    """

    class TypeMarqueur(models.TextChoices):
        INFO = 'info', _('Information')
        ALERTE = 'alerte', _('Alerte')
        PROBLEME = 'probleme', _('Problème')
        NOTE = 'note', _('Note')

    # Identification
    titre = models.CharField(_('Titre'), max_length=255)
    description = models.TextField(_('Description'), blank=True)
    type_marqueur = models.CharField(
        _('Type'),
        max_length=20,
        choices=TypeMarqueur.choices,
        default=TypeMarqueur.INFO
    )

    # Position
    latitude = models.DecimalField(
        _('Latitude'),
        max_digits=10,
        decimal_places=8,
        validators=[MinValueValidator(-90), MaxValueValidator(90)]
    )
    longitude = models.DecimalField(
        _('Longitude'),
        max_digits=11,
        decimal_places=8,
        validators=[MinValueValidator(-180), MaxValueValidator(180)]
    )

    # Association
    site = models.ForeignKey(
        'sites.Site',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='marqueurs',
        verbose_name=_('Site associé')
    )
    couche = models.ForeignKey(
        CoucheCartographique,
        on_delete=models.CASCADE,
        related_name='marqueurs',
        verbose_name=_('Couche')
    )

    # Affichage
    couleur = models.CharField(
        _('Couleur'),
        max_length=7,
        default='#3b82f6',
        help_text=_('Code couleur hexadécimal')
    )
    icone = models.CharField(
        _('Icône'),
        max_length=50,
        default='fas fa-map-marker-alt',
        help_text=_('Classe CSS FontAwesome')
    )

    # Visibilité
    is_visible = models.BooleanField(_('Visible'), default=True)
    date_debut = models.DateTimeField(_('Visible à partir de'), null=True, blank=True)
    date_fin = models.DateTimeField(_('Visible jusqu\'à'), null=True, blank=True)

    # Métadonnées
    created_at = models.DateTimeField(_('Créé le'), auto_now_add=True)
    updated_at = models.DateTimeField(_('Modifié le'), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='marqueurs_created',
        verbose_name=_('Créé par')
    )

    class Meta:
        verbose_name = _('Marqueur personnalisé')
        verbose_name_plural = _('Marqueurs personnalisés')
        ordering = ['-created_at']

    def __str__(self):
        return self.titre

    @property
    def is_currently_visible(self):
        """Vérifie si le marqueur est actuellement visible"""
        from django.utils import timezone
        now = timezone.now()

        if not self.is_visible:
            return False

        if self.date_debut and now < self.date_debut:
            return False

        if self.date_fin and now > self.date_fin:
            return False

        return True

    def get_type_color(self):
        """Retourne la couleur associée au type"""
        colors = {
            self.TypeMarqueur.INFO: 'blue',
            self.TypeMarqueur.ALERTE: 'yellow',
            self.TypeMarqueur.PROBLEME: 'red',
            self.TypeMarqueur.NOTE: 'green',
        }
        return colors.get(self.type_marqueur, 'blue')

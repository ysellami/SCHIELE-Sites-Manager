from django.db import models
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal

User = get_user_model()


class KPI(models.Model):
    """
    Indicateurs de performance clés
    """

    class TypeKPI(models.TextChoices):
        NOMBRE = 'nombre', _('Nombre')
        POURCENTAGE = 'pourcentage', _('Pourcentage')
        MONTANT = 'montant', _('Montant')
        DUREE = 'duree', _('Durée')

    # Identification
    nom = models.CharField(_('Nom'), max_length=100, unique=True)
    description = models.TextField(_('Description'), blank=True)
    type_kpi = models.CharField(
        _('Type'),
        max_length=20,
        choices=TypeKPI.choices,
        default=TypeKPI.NOMBRE
    )

    # Configuration
    unite = models.CharField(_('Unité'), max_length=20, blank=True)
    objectif = models.DecimalField(
        _('Objectif'),
        max_digits=15,
        decimal_places=2,
        null=True,
        blank=True
    )
    seuil_alerte = models.DecimalField(
        _('Seuil d\'alerte'),
        max_digits=15,
        decimal_places=2,
        null=True,
        blank=True
    )

    # Affichage
    couleur = models.CharField(
        _('Couleur'),
        max_length=7,
        default='#3b82f6',
        help_text=_('Code couleur hexadécimal')
    )
    icone = models.CharField(
        _('Icône FontAwesome'),
        max_length=50,
        default='fas fa-chart-bar',
        help_text=_('Classe CSS FontAwesome')
    )
    ordre = models.IntegerField(_('Ordre'), default=0)

    # Métadonnées
    is_active = models.BooleanField(_('Actif'), default=True)
    created_at = models.DateTimeField(_('Créé le'), auto_now_add=True)

    class Meta:
        verbose_name = _('KPI')
        verbose_name_plural = _('KPIs')
        ordering = ['ordre', 'nom']

    def __str__(self):
        return self.nom


class ValeurKPI(models.Model):
    """
    Valeurs historiques des KPIs
    """
    kpi = models.ForeignKey(
        KPI,
        on_delete=models.CASCADE,
        related_name='valeurs',
        verbose_name=_('KPI')
    )

    # Valeur
    valeur = models.DecimalField(
        _('Valeur'),
        max_digits=15,
        decimal_places=2
    )

    # Contexte
    site = models.ForeignKey(
        'sites.Site',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='kpi_valeurs',
        verbose_name=_('Site')
    )

    # Période
    date_mesure = models.DateTimeField(_('Date de mesure'))
    periode_debut = models.DateField(_('Début période'), null=True, blank=True)
    periode_fin = models.DateField(_('Fin période'), null=True, blank=True)

    # Métadonnées
    created_at = models.DateTimeField(_('Créé le'), auto_now_add=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='kpi_valeurs_created',
        verbose_name=_('Créé par')
    )

    class Meta:
        verbose_name = _('Valeur KPI')
        verbose_name_plural = _('Valeurs KPI')
        ordering = ['-date_mesure']
        unique_together = ['kpi', 'site', 'date_mesure']

    def __str__(self):
        site_str = f" - {self.site.code_site}" if self.site else ""
        return f"{self.kpi.nom}: {self.valeur}{site_str}"

    @property
    def ecart_objectif(self):
        """Calcule l'écart par rapport à l'objectif"""
        if self.kpi.objectif:
            return self.valeur - self.kpi.objectif
        return None

    @property
    def taux_atteinte_objectif(self):
        """Calcule le taux d'atteinte de l'objectif en %"""
        if self.kpi.objectif and self.kpi.objectif > 0:
            return (self.valeur / self.kpi.objectif) * 100
        return None

    @property
    def is_alerte(self):
        """Vérifie si la valeur déclenche une alerte"""
        if self.kpi.seuil_alerte:
            return self.valeur >= self.kpi.seuil_alerte
        return False


class Dashboard(models.Model):
    """
    Tableaux de bord personnalisés
    """
    nom = models.CharField(_('Nom'), max_length=100)
    description = models.TextField(_('Description'), blank=True)

    # Configuration
    kpis = models.ManyToManyField(
        KPI,
        through='DashboardKPI',
        related_name='dashboards',
        verbose_name=_('KPIs')
    )

    # Permissions
    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='dashboards_owned',
        verbose_name=_('Propriétaire')
    )
    is_public = models.BooleanField(_('Public'), default=False)
    shared_with = models.ManyToManyField(
        User,
        blank=True,
        related_name='dashboards_shared',
        verbose_name=_('Partagé avec')
    )

    # Métadonnées
    created_at = models.DateTimeField(_('Créé le'), auto_now_add=True)
    updated_at = models.DateTimeField(_('Modifié le'), auto_now=True)

    class Meta:
        verbose_name = _('Tableau de bord')
        verbose_name_plural = _('Tableaux de bord')
        ordering = ['nom']

    def __str__(self):
        return self.nom


class DashboardKPI(models.Model):
    """
    Association entre Dashboard et KPI avec configuration
    """
    dashboard = models.ForeignKey(Dashboard, on_delete=models.CASCADE)
    kpi = models.ForeignKey(KPI, on_delete=models.CASCADE)

    # Position et taille
    position_x = models.IntegerField(_('Position X'), default=0)
    position_y = models.IntegerField(_('Position Y'), default=0)
    largeur = models.IntegerField(_('Largeur'), default=1)
    hauteur = models.IntegerField(_('Hauteur'), default=1)

    # Configuration d'affichage
    titre_personnalise = models.CharField(_('Titre personnalisé'), max_length=100, blank=True)
    couleur_personnalisee = models.CharField(_('Couleur personnalisée'), max_length=7, blank=True)

    class Meta:
        verbose_name = _('KPI de tableau de bord')
        verbose_name_plural = _('KPIs de tableau de bord')
        unique_together = ['dashboard', 'kpi']

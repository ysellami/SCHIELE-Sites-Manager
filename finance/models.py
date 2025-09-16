from django.db import models
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from django.core.validators import MinValueValidator
from django.urls import reverse
from decimal import Decimal

User = get_user_model()


class Budget(models.Model):
    """
    Budget prévisionnel d'un site
    """
    site = models.OneToOneField(
        'sites.Site',
        on_delete=models.CASCADE,
        related_name='budget',
        verbose_name=_('Site')
    )

    # Montants prévisionnels
    montant_total = models.DecimalField(
        _('Montant total (MAD)'),
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    montant_travaux = models.DecimalField(
        _('Montant travaux (MAD)'),
        max_digits=15,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)]
    )
    montant_equipements = models.DecimalField(
        _('Montant équipements (MAD)'),
        max_digits=15,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)]
    )
    montant_etudes = models.DecimalField(
        _('Montant études (MAD)'),
        max_digits=15,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)]
    )
    montant_divers = models.DecimalField(
        _('Montant divers (MAD)'),
        max_digits=15,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)]
    )

    # Dates
    date_creation = models.DateTimeField(_('Date de création'), auto_now_add=True)
    date_validation = models.DateTimeField(_('Date de validation'), null=True, blank=True)

    # Métadonnées
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='budgets_created',
        verbose_name=_('Créé par')
    )
    validated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='budgets_validated',
        verbose_name=_('Validé par')
    )

    class Meta:
        verbose_name = _('Budget')
        verbose_name_plural = _('Budgets')

    def __str__(self):
        return f"Budget {self.site.code_site}"

    def get_absolute_url(self):
        return reverse('finance:budget_detail', kwargs={'pk': self.pk})

    @property
    def is_validated(self):
        return self.date_validation is not None

    @property
    def montant_engage(self):
        """Montant total engagé (facturé)"""
        return self.site.montant_facture

    @property
    def montant_realise(self):
        """Montant total réalisé (payé)"""
        return self.site.montant_paye

    @property
    def taux_engagement(self):
        """Taux d'engagement du budget"""
        if self.montant_total > 0:
            return (self.montant_engage / self.montant_total) * 100
        return 0

    @property
    def taux_realisation(self):
        """Taux de réalisation du budget"""
        if self.montant_total > 0:
            return (self.montant_realise / self.montant_total) * 100
        return 0

    @property
    def reste_a_engager(self):
        """Montant restant à engager"""
        return self.montant_total - self.montant_engage

    @property
    def reste_a_realiser(self):
        """Montant restant à réaliser"""
        return self.montant_engage - self.montant_realise

    @property
    def is_depassement(self):
        """Vérifie s'il y a dépassement budgétaire"""
        return self.montant_engage > self.montant_total

    @property
    def pourcentage_depassement(self):
        """Pourcentage de dépassement"""
        if self.montant_total > 0 and self.is_depassement:
            return ((self.montant_engage - self.montant_total) / self.montant_total) * 100
        return 0

    @property
    def is_alerte_budget(self):
        """Alerte si engagement > 80% du budget"""
        return self.taux_engagement > 80

    @property
    def statut_budget(self):
        """Statut du budget basé sur l'avancement"""
        if not self.is_validated:
            return 'brouillon'
        elif self.taux_engagement == 0:
            return 'valide'
        elif self.taux_engagement < 100:
            return 'execute'
        else:
            return 'cloture'


class Facture(models.Model):
    """
    Factures émises pour un site
    """

    class TypeFacture(models.TextChoices):
        AVANCE = 'avance', _('Avance')
        SITUATION = 'situation', _('Situation')
        SOLDE = 'solde', _('Solde')
        PENALITE = 'penalite', _('Pénalité')

    class StatutFacture(models.TextChoices):
        BROUILLON = 'brouillon', _('Brouillon')
        EMISE = 'emise', _('Émise')
        ENVOYEE = 'envoyee', _('Envoyée')
        PAYEE = 'payee', _('Payée')
        ANNULEE = 'annulee', _('Annulée')

    # Identification
    numero = models.CharField(_('Numéro'), max_length=50, unique=True)
    site = models.ForeignKey(
        'sites.Site',
        on_delete=models.CASCADE,
        related_name='factures',
        verbose_name=_('Site')
    )

    # Type et statut
    type_facture = models.CharField(
        _('Type de facture'),
        max_length=20,
        choices=TypeFacture.choices,
        default=TypeFacture.SITUATION
    )
    statut = models.CharField(
        _('Statut'),
        max_length=20,
        choices=StatutFacture.choices,
        default=StatutFacture.BROUILLON
    )

    # Montants
    montant_ht = models.DecimalField(
        _('Montant HT (MAD)'),
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    taux_tva = models.DecimalField(
        _('Taux TVA (%)'),
        max_digits=5,
        decimal_places=2,
        default=20,
        validators=[MinValueValidator(0), MinValueValidator(100)]
    )
    montant_tva = models.DecimalField(
        _('Montant TVA (MAD)'),
        max_digits=15,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)]
    )
    montant_ttc = models.DecimalField(
        _('Montant TTC (MAD)'),
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )

    # Dates
    date_emission = models.DateField(_('Date d\'émission'))
    date_echeance = models.DateField(_('Date d\'échéance'), null=True, blank=True)
    date_paiement = models.DateField(_('Date de paiement'), null=True, blank=True)

    # Métadonnées
    created_at = models.DateTimeField(_('Créé le'), auto_now_add=True)
    updated_at = models.DateTimeField(_('Modifié le'), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='factures_created',
        verbose_name=_('Créé par')
    )

    class Meta:
        verbose_name = _('Facture')
        verbose_name_plural = _('Factures')
        ordering = ['-date_emission']

    def __str__(self):
        return f"Facture {self.numero} - {self.site.code_site}"

    def get_absolute_url(self):
        return reverse('finance:facture_detail', kwargs={'pk': self.pk})

    def save(self, *args, **kwargs):
        # Calcul automatique de la TVA et du TTC
        self.montant_tva = (self.montant_ht * self.taux_tva) / 100
        self.montant_ttc = self.montant_ht + self.montant_tva
        super().save(*args, **kwargs)

    @property
    def is_payee(self):
        return self.statut == self.StatutFacture.PAYEE

    @property
    def is_en_retard(self):
        """Vérifie si la facture est en retard de paiement"""
        from django.utils import timezone
        if self.date_echeance and self.statut != self.StatutFacture.PAYEE:
            return self.date_echeance < timezone.now().date()
        return False

    @property
    def jours_retard(self):
        """Nombre de jours de retard"""
        if self.is_en_retard:
            from django.utils import timezone
            return (timezone.now().date() - self.date_echeance).days
        return 0

    def get_statut_color(self):
        """Retourne la couleur associée au statut"""
        colors = {
            self.StatutFacture.BROUILLON: 'gray',
            self.StatutFacture.EMISE: 'blue',
            self.StatutFacture.ENVOYEE: 'yellow',
            self.StatutFacture.PAYEE: 'green',
            self.StatutFacture.ANNULEE: 'red',
        }
        return colors.get(self.statut, 'gray')

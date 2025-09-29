from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal


class DashboardKPI(models.Model):
    """
    Modèle pour stocker les KPI calculés du dashboard
    Optimise les performances en évitant les recalculs à chaque affichage
    """

    class KPIType(models.TextChoices):
        # KPI Sites
        TOTAL_SITES = 'total_sites', 'Total Sites'
        SITES_OUVERTS = 'sites_ouverts', 'Sites Ouverts'
        SITES_LIVRES = 'sites_livres', 'Sites Livrés'
        SITES_MISE_EN_SERVICE = 'sites_mise_en_service', 'Sites Mise en Service'
        SITES_MISE_EN_EAU = 'sites_mise_en_eau', 'Sites Mise en Eau'
        SITES_EN_RECEPTION = 'sites_en_reception', 'Sites en Réception'
        SITES_RECEPTIONNES = 'sites_receptionnes', 'Sites Réceptionnés'
        SITES_BLOQUES = 'sites_bloques', 'Sites Bloqués'
        SITES_EN_RETARD = 'sites_en_retard', 'Sites en Retard'
        SITES_EN_COURS = 'sites_en_cours', 'Sites en Cours'
        SITES_OPERATIONNELS = 'sites_operationnels', 'Sites Opérationnels'
        SITES_MANQUE_EAU = 'sites_manque_eau', 'Sites Manquant Ressources Eau'

        # KPI Pourcentages
        POURCENTAGE_EN_COURS = 'pourcentage_en_cours', 'Pourcentage En Cours'
        POURCENTAGE_EN_RETARD = 'pourcentage_en_retard', 'Pourcentage En Retard'
        POURCENTAGE_OPERATIONNELS = 'pourcentage_operationnels', 'Pourcentage Opérationnels'
        AVANCEMENT_MOYEN = 'avancement_moyen', 'Avancement Moyen'

        # KPI Financiers
        BUDGET_TOTAL = 'budget_total', 'Budget Total'
        MONTANT_FACTURE_TOTAL = 'montant_facture_total', 'Montant Facturé Total'
        MONTANT_PAYE_TOTAL = 'montant_paye_total', 'Montant Payé Total'
        TAUX_FACTURATION = 'taux_facturation', 'Taux de Facturation'
        TAUX_ENCAISSEMENT = 'taux_encaissement', 'Taux d\'Encaissement'
        PV_PREVUE_TOTAL = 'pv_prevue_total', 'Prix de Vente Prévu Total'
        MARGE_PREVUE_TOTAL = 'marge_prevue_total', 'Marge Prévue Totale'
        TAUX_MARGE_PREVUE = 'taux_marge_prevue', 'Taux de Marge Prévu'

        # KPI Techniques
        CAPACITE_TOTALE_LPS = 'capacite_totale_lps', 'Capacité Totale (L/s)'
        SITES_AVEC_GPS = 'sites_avec_gps', 'Sites avec Coordonnées GPS'
        SITES_ESSAIS_POMPAGE = 'sites_essais_pompage', 'Sites avec Essais Pompage'
        SITES_ANALYSE_EAU = 'sites_analyse_eau', 'Sites avec Analyse Eau'
        SITES_VALIDES_CLS = 'sites_valides_cls', 'Sites Validés CLS'
        SITES_RISQUE_PENALITE = 'sites_risque_penalite', 'Sites Risque Pénalité'
        SITES_CRITICITE_ELEVEE = 'sites_criticite_elevee', 'Sites Criticité Élevée'

        # KPI Tâches
        TOTAL_TACHES = 'total_taches', 'Total Tâches'
        TACHES_TERMINEES = 'taches_terminees', 'Tâches Terminées'
        TACHES_EN_COURS = 'taches_en_cours', 'Tâches En Cours'
        TACHES_EN_RETARD = 'taches_en_retard', 'Tâches En Retard'
        TACHES_A_FAIRE = 'taches_a_faire', 'Tâches À Faire'

        # KPI Statuts Spécifiques
        STATUT_LIVRAISON = 'statut_livraison', 'Statut Livraison'
        STATUT_MISE_EN_SERVICE = 'statut_mise_en_service', 'Statut Mise en Service'
        STATUT_MISE_EN_EAU = 'statut_mise_en_eau', 'Statut Mise en Eau'
        STATUT_RECEPTION = 'statut_reception', 'Statut Réception'

    # Champs principaux
    kpi_type = models.CharField(
        'Type de KPI',
        max_length=50,
        choices=KPIType.choices,
        unique=True,
        db_index=True
    )

    # Valeurs
    value_int = models.IntegerField(
        'Valeur Entière',
        null=True,
        blank=True,
        validators=[MinValueValidator(0)]
    )

    value_decimal = models.DecimalField(
        'Valeur Décimale',
        max_digits=15,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal('0.00'))]
    )

    value_percentage = models.FloatField(
        'Valeur Pourcentage',
        null=True,
        blank=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(100.0)]
    )

    # Métadonnées
    last_calculated = models.DateTimeField(
        'Dernière Calcul',
        default=timezone.now,
        db_index=True
    )

    calculation_duration = models.FloatField(
        'Durée de Calcul (secondes)',
        null=True,
        blank=True,
        validators=[MinValueValidator(0.0)]
    )

    is_valid = models.BooleanField(
        'Valide',
        default=True,
        help_text='Indique si la valeur est fiable'
    )

    error_message = models.TextField(
        'Message d\'Erreur',
        blank=True,
        help_text='Message d\'erreur si le calcul a échoué'
    )

    # Audit
    created_at = models.DateTimeField('Créé le', auto_now_add=True)
    updated_at = models.DateTimeField('Modifié le', auto_now=True)

    class Meta:
        verbose_name = 'KPI Dashboard'
        verbose_name_plural = 'KPIs Dashboard'
        ordering = ['kpi_type']
        indexes = [
            models.Index(fields=['kpi_type', 'last_calculated']),
            models.Index(fields=['is_valid', 'last_calculated']),
        ]

    def __str__(self):
        return f"{self.get_kpi_type_display()}: {self.get_display_value()}"

    def get_display_value(self):
        """Retourne la valeur formatée pour l'affichage"""
        if self.value_percentage is not None:
            return f"{self.value_percentage:.1f}%"
        elif self.value_decimal is not None:
            return f"{self.value_decimal:,.2f}"
        elif self.value_int is not None:
            return f"{self.value_int:,}"
        return "N/A"

    def get_value(self):
        """Retourne la valeur appropriée selon le type"""
        if self.value_percentage is not None:
            return self.value_percentage
        elif self.value_decimal is not None:
            return float(self.value_decimal)
        elif self.value_int is not None:
            return self.value_int
        return 0

    def is_stale(self, max_age_minutes=30):
        """Vérifie si le KPI est obsolète"""
        if not self.last_calculated:
            return True

        age = timezone.now() - self.last_calculated
        return age.total_seconds() > (max_age_minutes * 60)

    @classmethod
    def get_kpi_value(cls, kpi_type, default=0):
        """Récupère la valeur d'un KPI spécifique"""
        try:
            kpi = cls.objects.get(kpi_type=kpi_type, is_valid=True)
            return kpi.get_value()
        except cls.DoesNotExist:
            return default

    @classmethod
    def get_all_kpis(cls):
        """Récupère tous les KPI valides sous forme de dictionnaire"""
        kpis = cls.objects.filter(is_valid=True)
        return {kpi.kpi_type: kpi.get_value() for kpi in kpis}



class KPICalculationLog(models.Model):
    """
    Log des calculs de KPI pour monitoring et debug
    """

    class CalculationType(models.TextChoices):
        FULL_RECALCULATION = 'full', 'Recalcul Complet'
        PARTIAL_UPDATE = 'partial', 'Mise à Jour Partielle'
        TRIGGERED_UPDATE = 'triggered', 'Mise à Jour Déclenchée'
        MANUAL_UPDATE = 'manual', 'Mise à Jour Manuelle'

    calculation_type = models.CharField(
        'Type de Calcul',
        max_length=20,
        choices=CalculationType.choices
    )

    kpis_updated = models.JSONField(
        'KPIs Mis à Jour',
        help_text='Liste des KPIs qui ont été recalculés'
    )

    total_duration = models.FloatField(
        'Durée Totale (secondes)',
        validators=[MinValueValidator(0.0)]
    )

    success_count = models.IntegerField(
        'Nombre de Succès',
        validators=[MinValueValidator(0)]
    )

    error_count = models.IntegerField(
        'Nombre d\'Erreurs',
        validators=[MinValueValidator(0)]
    )

    triggered_by = models.CharField(
        'Déclenché Par',
        max_length=100,
        help_text='Signal, utilisateur, ou système qui a déclenché le calcul'
    )

    created_at = models.DateTimeField('Créé le', auto_now_add=True)

    class Meta:
        verbose_name = 'Log Calcul KPI'
        verbose_name_plural = 'Logs Calculs KPI'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['calculation_type', '-created_at']),
        ]

    def __str__(self):
        return f"{self.get_calculation_type_display()} - {self.created_at.strftime('%Y-%m-%d %H:%M:%S')}"

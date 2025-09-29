from django.db import models
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from django.core.validators import MinValueValidator, MaxValueValidator
from django.urls import reverse

User = get_user_model()


class Site(models.Model):
    """
    Modèle complet pour les sites/stations de dessalement et déminéralisation
    Intégration de TOUS les champs requis selon les spécifications Schiele Maroc
    """

    class TypeTraitement(models.TextChoices):
        DESSALEMENT = 'dessalement', _('Dessalement')
        DEMINERALISATION = 'demineralisation', _('Déminéralisation')

    class Statut(models.TextChoices):
        NON_LANCE = 'non_lance', _('Non lancé')
        EN_PREPARATION = 'en_preparation', _('En préparation')
        EN_EXECUTION = 'en_execution', _('En exécution')
        MISE_EN_SERVICE = 'mise_en_service', _('Mise en service')
        MISE_EN_EAU = 'mise_en_eau', _('Mise en eau')
        LIVRE = 'livre', _('Livré')
        RECEPTIONNE = 'receptionne', _('Réceptionné')
        BLOQUE = 'bloque', _('Bloqué')

    class SituationForage(models.TextChoices):
        NON_REALISE = 'non_realise', _('Non réalisé')
        EN_COURS = 'en_cours', _('En cours')
        TERMINE = 'termine', _('Terminé')
        VALIDE = 'valide', _('Validé')

    class Criticite(models.TextChoices):
        FAIBLE = 'faible', _('Faible')
        MOYENNE = 'moyenne', _('Moyenne')
        ELEVEE = 'elevee', _('Élevée')
        CRITIQUE = 'critique', _('Critique')

    # === CHAMPS PRINCIPAUX REQUIS - IDENTIFICATION ===
    region = models.CharField(_('Région'), max_length=100)
    code_station = models.CharField(
        _('Code Station'),
        max_length=50,
        unique=True,
        help_text=_('Code unique de la station - Identifiant principal')
    )
    province = models.CharField(_('Province'), max_length=100)
    libelle = models.CharField(
        _('Libellé'),
        max_length=255,
        help_text=_('Nom complet de la station')
    )
    
    # Type et capacité
    type_de_traitement = models.CharField(
        _('Type de traitement'),
        max_length=20,
        choices=TypeTraitement.choices,
        default=TypeTraitement.DESSALEMENT
    )
    capacite_en_lps = models.DecimalField(
        _('Capacité en L/s'),
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0.01)],
        help_text=_('Capacité en litres par seconde')
    )

    # === DATES IMPORTANTES ===
    date_dos = models.DateField(_('Date d\'OS'), null=True, blank=True)
    date_dernier_forage = models.DateField(_('Date dernier Forage'), null=True, blank=True)

    # === ÉTUDES ET VALIDATIONS ===
    essais_de_pompage = models.BooleanField(_('Essais de pompage'), default=False)
    analyse_de_la_qualite_deau = models.BooleanField(_('Analyse de la qualité d\'eau'), default=False)
    validation_definitive_du_site_par_la_cls = models.BooleanField(
        _('Validation définitive du site par la CLS'),
        default=False
    )

    # === PHASES DE TRAVAUX - DATES DÉBUT/FIN ===
    # Génie Civil
    gc_debut = models.DateField(_('GC Début'), null=True, blank=True)
    gc_fin = models.DateField(_('GC Fin'), null=True, blank=True)

    # Raccordement EB (Eau Brute)
    raccordement_eb_debut = models.DateField(_('Raccordement EB Début'), null=True, blank=True)
    raccordement_eb_fin = models.DateField(_('Raccordement EB Fin'), null=True, blank=True)

    # Hydraulique interne
    hydraulique_interne_debut = models.DateField(_('Hydraulique interne Début'), null=True, blank=True)
    hydraulique_interne_fin = models.DateField(_('Hydraulique interne Fin'), null=True, blank=True)

    # Raccordement ET (Eau Traitée)
    raccordement_et_debut = models.DateField(_('Raccordement ET Début'), null=True, blank=True)
    raccordement_et_fin = models.DateField(_('Raccordement ET Fin'), null=True, blank=True)

    # Rejet
    rejet_debut = models.DateField(_('Rejet Début'), null=True, blank=True)
    rejet_fin = models.DateField(_('Rejet Fin'), null=True, blank=True)

    # === PHASES ÉLECTRIQUES ===
    reception_devis_raccord_elec = models.DateField(_('Réception devis Raccord Elec'), null=True, blank=True)
    raccord_elec_debut = models.DateField(_('Raccord Elec Début'), null=True, blank=True)
    raccord_elec_fin = models.DateField(_('Raccord Elec Fin'), null=True, blank=True)
    raccord_elec_pose_compteur = models.DateField(_('Raccord Elec Pose Compteur'), null=True, blank=True)

    # === MISE EN SERVICE ===
    mise_en_service_debut = models.DateField(_('Mise En Service Début'), null=True, blank=True)
    mise_en_service_fin = models.DateField(_('Mise En Service Fin'), null=True, blank=True)
    mise_en_eau = models.DateField(_('Mise En Eau'), null=True, blank=True)

    # === INFORMATIONS COMPLÉMENTAIRES ===
    situation_forage = models.CharField(
        _('Situation forage'),
        max_length=20,
        choices=SituationForage.choices,
        default=SituationForage.NON_REALISE
    )
    commentaires = models.TextField(_('Commentaires'), blank=True)

    # Réception et validation
    reception_provisoire = models.DateField(_('Réception provisoire'), null=True, blank=True)

    # Responsables
    chef_de_projet = models.CharField(_('Chef de Projet'), max_length=255, blank=True)
    responsable_travaux = models.CharField(_('Responsable Travaux'), max_length=255, blank=True)

    # Planning contractuel
    pv_prevue = models.DecimalField(
        _('Prix de vente prévu (MAD)'),
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        null=True,
        blank=True,
        help_text=_('Prix de vente prévu du site en MAD')
    )
    date_de_fin_contractuelle = models.DateField(_('Date de Fin Contractuelle'), null=True, blank=True)
    date_de_fin_prevue = models.DateField(_('Date de fin prévue'), null=True, blank=True)

    # Délais et risques
    delai_globale = models.IntegerField(_('Délai globale (jours)'), null=True, blank=True)
    depassement = models.IntegerField(_('Dépassement (jours)'), default=0)
    risque_de_penalite = models.BooleanField(_('Risque de pénalité'), default=False)
    criticite = models.CharField(
        _('Criticité'),
        max_length=20,
        choices=Criticite.choices,
        default=Criticite.FAIBLE
    )

    # === STATUT ET AVANCEMENT ===
    statut = models.CharField(
        _('Statut'),
        max_length=20,
        choices=Statut.choices,
        default=Statut.EN_PREPARATION
    )
    avancement = models.IntegerField(
        _('Avancement (%)'),
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )

    # === CHAMPS FINANCIERS ===
    budget_previsionnel = models.DecimalField(
        _('Budget prévisionnel (MAD)'),
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        null=True,
        blank=True
    )
    montant_facture = models.DecimalField(
        _('Montant facturé (MAD)'),
        max_digits=15,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
        help_text=_('Montant total facturé')
    )
    montant_paye = models.DecimalField(
        _('Montant payé (MAD)'),
        max_digits=15,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
        help_text=_('Montant effectivement payé')
    )

    # === DATES CONTRACTUELLES ===
    date_debut_contractuelle = models.DateField(
        _('Date début contractuelle'),
        null=True,
        blank=True,
        help_text=_('Date de début prévue au contrat')
    )
    date_fin_contractuelle = models.DateField(
        _('Date fin contractuelle'),
        null=True,
        blank=True,
        help_text=_('Date de fin prévue au contrat')
    )

    # Dates effectives
    date_debut_effective = models.DateField(
        _('Date début effective'),
        null=True,
        blank=True,
        help_text=_('Date de début réelle des travaux')
    )
    date_fin_effective = models.DateField(
        _('Date fin effective'),
        null=True,
        blank=True,
        help_text=_('Date de fin réelle des travaux')
    )

    # === ACTEURS DU PROJET ===
    maitre_oeuvre = models.CharField(
        _('Maître d\'œuvre'),
        max_length=255,
        blank=True,
        help_text=_('Entreprise maître d\'œuvre')
    )
    entreprise_principale = models.CharField(
        _('Entreprise principale'),
        max_length=255,
        blank=True,
        help_text=_('Entreprise principale des travaux')
    )

    # Liens vers utilisateurs
    responsable_site = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sites_responsable',
        verbose_name=_('Responsable du site')
    )
    chef_projet = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sites_chef_projet',
        verbose_name=_('Chef de projet'),
        help_text=_('Chef de projet assigné')
    )

    # === GÉOLOCALISATION ===
    latitude = models.DecimalField(
        _('Latitude'),
        max_digits=10,
        decimal_places=8,
        validators=[MinValueValidator(-90), MaxValueValidator(90)],
        null=True,
        blank=True
    )
    longitude = models.DecimalField(
        _('Longitude'),
        max_digits=11,
        decimal_places=8,
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
        null=True,
        blank=True
    )

    # === MÉTADONNÉES ===
    is_active = models.BooleanField(_('Actif'), default=True)
    created_at = models.DateTimeField(_('Créé le'), auto_now_add=True)
    updated_at = models.DateTimeField(_('Modifié le'), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='sites_created',
        verbose_name=_('Créé par')
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='sites_updated',
        verbose_name=_('Modifié par')
    )

    class Meta:
        verbose_name = _('Station')
        verbose_name_plural = _('Stations')
        ordering = ['code_station']
        constraints = [
            models.CheckConstraint(
                check=models.Q(avancement__gte=0, avancement__lte=100),
                name='site_avancement_valide'
            ),
            models.CheckConstraint(
                check=models.Q(montant_paye__lte=models.F('montant_facture')),
                name='site_montant_paye_inferieur_facture'
            ),
        ]
        indexes = [
            models.Index(fields=['statut', 'region']),
            models.Index(fields=['type_de_traitement', 'statut']),
            models.Index(fields=['date_de_fin_contractuelle', 'statut']),
            models.Index(fields=['responsable_site', 'statut']),
            models.Index(fields=['updated_at']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return f"{self.code_station} - {self.libelle}"

    def get_absolute_url(self):
        return reverse('sites:site_detail', kwargs={'pk': self.pk})

    @property
    def taux_avancement_display(self):
        """Retourne l'avancement avec le symbole %"""
        return f"{self.avancement}%"

    @property
    def taux_facturation(self):
        """Calcule le taux de facturation"""
        if self.budget_previsionnel and self.budget_previsionnel > 0:
            return (self.montant_facture / self.budget_previsionnel) * 100
        return 0

    @property
    def taux_encaissement(self):
        """Calcule le taux d'encaissement"""
        if self.montant_facture and self.montant_facture > 0:
            return (self.montant_paye / self.montant_facture) * 100
        return 0

    @property
    def ecart_budgetaire(self):
        """Calcule l'écart budgétaire"""
        if self.budget_previsionnel:
            return self.montant_facture - self.budget_previsionnel
        return 0

    @property
    def is_en_retard(self):
        """Vérifie si le site est en retard"""
        from django.utils import timezone
        if self.date_de_fin_contractuelle and self.date_de_fin_contractuelle < timezone.now().date():
            if self.statut not in [self.Statut.LIVRE, self.Statut.RECEPTIONNE]:
                return True
        return False

    @property
    def has_coordinates(self):
        """Vérifie si le site a des coordonnées GPS"""
        return self.latitude is not None and self.longitude is not None

    @property
    def phases_terminees(self):
        """Compte le nombre de phases terminées"""
        phases = [
            (self.gc_debut, self.gc_fin),
            (self.raccordement_eb_debut, self.raccordement_eb_fin),
            (self.hydraulique_interne_debut, self.hydraulique_interne_fin),
            (self.raccordement_et_debut, self.raccordement_et_fin),
            (self.rejet_debut, self.rejet_fin),
            (self.raccord_elec_debut, self.raccord_elec_fin),
            (self.mise_en_service_debut, self.mise_en_service_fin),
        ]
        return sum(1 for debut, fin in phases if debut and fin)

    @property
    def pourcentage_phases_terminees(self):
        """Calcule le pourcentage de phases terminées"""
        total_phases = 7  # Nombre total de phases
        return (self.phases_terminees / total_phases) * 100

    @property
    def duree_gc(self):
        """Calcule la durée du génie civil en jours"""
        if self.gc_debut and self.gc_fin:
            return (self.gc_fin - self.gc_debut).days
        return None

    # Propriétés d'alias pour compatibilité
    @property
    def code_site(self):
        """Alias pour compatibilité avec l'ancien code"""
        return self.code_station

    @property
    def capacite_lps(self):
        """Alias pour compatibilité"""
        return self.capacite_en_lps

    @property
    def nom_site(self):
        """Alias pour compatibilité"""
        return self.libelle

    @property
    def type_traitement(self):
        """Alias pour compatibilité"""
        return self.type_de_traitement

    @property
    def capacite_nominale(self):
        """Alias pour compatibilité"""
        return self.capacite_en_lps

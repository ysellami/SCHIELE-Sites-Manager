from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from decimal import Decimal

from .models import Site
from users.models import User


class SiteForm(forms.ModelForm):
    """
    Formulaire pour la création et modification des stations
    """

    class Meta:
        model = Site
        fields = [
            # Identification de base
            'region', 'code_station', 'province', 'libelle',
            'type_de_traitement', 'capacite_en_lps',

            # Dates importantes
            'date_dos', 'date_dernier_forage',

            # Études et validations
            'essais_de_pompage', 'analyse_de_la_qualite_deau',
            'validation_definitive_du_site_par_la_cls',

            # Phases de travaux - Génie Civil
            'gc_debut', 'gc_fin',

            # Phases de travaux - Raccordements
            'raccordement_eb_debut', 'raccordement_eb_fin',
            'hydraulique_interne_debut', 'hydraulique_interne_fin',
            'raccordement_et_debut', 'raccordement_et_fin',
            'rejet_debut', 'rejet_fin',

            # Phases de travaux - Électricité
            'reception_devis_raccord_elec', 'raccord_elec_debut',
            'raccord_elec_fin', 'raccord_elec_pose_compteur',

            # Mise en service
            'mise_en_service_debut', 'mise_en_service_fin', 'mise_en_eau',

            # Informations complémentaires
            'situation_forage', 'commentaires', 'reception_provisoire',
            'chef_de_projet', 'responsable_travaux',

            # Planning contractuel
            'pv_prevue', 'date_de_fin_contractuelle', 'date_de_fin_prevue',

            # Délais et risques
            'delai_globale', 'depassement', 'risque_de_penalite', 'criticite',

            # Géolocalisation
            'latitude', 'longitude',

            # Statut et avancement
            'statut', 'avancement',

            # Responsabilités
            'responsable_site', 'chef_projet',

            # Données financières
            'budget_previsionnel', 'montant_facture', 'montant_paye',

            # Dates contractuelles
            'date_debut_contractuelle', 'date_fin_contractuelle',
            'date_debut_effective', 'date_fin_effective',

            # Acteurs du projet
            'maitre_oeuvre', 'entreprise_principale',
        ]
        
        widgets = {
            # Champs texte de base
            'code_station': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: SO-TAT-DEM-001'
            }),
            'libelle': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: Station DEM de Tata'
            }),
            'region': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: Souss-Massa'
            }),
            'province': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: Tata'
            }),
            'region': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: Souss-Massa'
            }),
            'province': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: Tata'
            }),

            # Champs numériques
            'capacite_en_lps': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '0',
                'step': '0.01'
            }),
            'latitude': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '33.5731',
                'step': '0.000001'
            }),
            'longitude': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '-7.5898',
                'step': '0.000001'
            }),
            'avancement': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '0',
                'min': '0',
                'max': '100'
            }),
            'delai_globale': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '365'
            }),
            'depassement': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '0'
            }),

            # Champs de sélection
            'type_de_traitement': forms.Select(attrs={'class': 'form-control'}),
            'statut': forms.Select(attrs={'class': 'form-control'}),
            'situation_forage': forms.Select(attrs={'class': 'form-control'}),
            'criticite': forms.Select(attrs={'class': 'form-control'}),
            'responsable_site': forms.Select(attrs={'class': 'form-control'}),

            # Champs texte longs
            'chef_de_projet': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nom du chef de projet'
            }),
            'responsable_travaux': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nom du responsable travaux'
            }),
            'commentaires': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Commentaires et observations...'
            }),

            # Champs booléens
            'essais_de_pompage': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'analyse_de_la_qualite_deau': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'validation_definitive_du_site_par_la_cls': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'risque_de_penalite': forms.CheckboxInput(attrs={'class': 'form-check-input'}),

            # Champs financiers
            'budget_previsionnel': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '0.00',
                'step': '0.01'
            }),
            'montant_facture': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '0.00',
                'step': '0.01'
            }),
            'montant_paye': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '0.00',
                'step': '0.01'
            }),

            # Champs texte pour acteurs
            'maitre_oeuvre': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nom du maître d\'œuvre'
            }),
            'entreprise_principale': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nom de l\'entreprise principale'
            }),

            # Sélection chef de projet
            'chef_projet': forms.Select(attrs={'class': 'form-control'}),
            
            # Champs de date - Dates importantes
            'date_dos': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'date_dernier_forage': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),

            # Champs de date - Phases de travaux
            'gc_debut': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'gc_fin': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'raccordement_eb_debut': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'raccordement_eb_fin': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'hydraulique_interne_debut': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'hydraulique_interne_fin': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'raccordement_et_debut': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'raccordement_et_fin': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'rejet_debut': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'rejet_fin': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),

            # Champs de date - Électricité
            'reception_devis_raccord_elec': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'raccord_elec_debut': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'raccord_elec_fin': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'raccord_elec_pose_compteur': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),

            # Champs de date - Mise en service
            'mise_en_service_debut': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'mise_en_service_fin': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'mise_en_eau': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),

            # Champs de date - Planning
            'reception_provisoire': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'pv_prevue': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'date_de_fin_contractuelle': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'date_de_fin_prevue': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),

            # Champs de date - Contractuelles
            'date_debut_contractuelle': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'date_fin_contractuelle': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'date_debut_effective': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'date_fin_effective': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }
        
        labels = {
            # Identification de base
            'region': 'Région',
            'code_station': 'Code Station',
            'province': 'Province',
            'libelle': 'Libellé',
            'type_de_traitement': 'Type de traitement',
            'capacite_en_lps': 'Capacité (L/s)',

            # Dates importantes
            'date_dos': 'Date d\'OS',
            'date_dernier_forage': 'Date dernier Forage',

            # Études et validations
            'essais_de_pompage': 'Essais de pompage',
            'analyse_de_la_qualite_deau': 'Analyse de la qualité d\'eau',
            'validation_definitive_du_site_par_la_cls': 'Validation définitive du site par la CLS',

            # Informations complémentaires
            'situation_forage': 'Situation forage',
            'commentaires': 'Commentaires',
            'reception_provisoire': 'Réception provisoire',
            'chef_de_projet': 'Chef de Projet',
            'responsable_travaux': 'Responsable Travaux',

            # Planning contractuel
            'pv_prevue': 'PV prévue',
            'date_de_fin_contractuelle': 'Date de Fin Contractuelle',
            'date_de_fin_prevue': 'Date de fin prévue',

            # Délais et risques
            'delai_globale': 'Délai globale (jours)',
            'depassement': 'Dépassement (jours)',
            'risque_de_penalite': 'Risque de pénalité',
            'criticite': 'Criticité',

            # Géolocalisation
            'latitude': 'Latitude',
            'longitude': 'Longitude',

            # Statut et avancement
            'statut': 'Statut',
            'avancement': 'Avancement (%)',
            'responsable_site': 'Responsable du site',
            'chef_projet': 'Chef de projet',

            # Données financières
            'budget_previsionnel': 'Budget prévisionnel (MAD)',
            'montant_facture': 'Montant facturé (MAD)',
            'montant_paye': 'Montant payé (MAD)',

            # Dates contractuelles
            'date_debut_contractuelle': 'Date début contractuelle',
            'date_fin_contractuelle': 'Date fin contractuelle',
            'date_debut_effective': 'Date début effective',
            'date_fin_effective': 'Date fin effective',

            # Acteurs du projet
            'maitre_oeuvre': 'Maître d\'œuvre',
            'entreprise_principale': 'Entreprise principale',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Filtrer les responsables selon les rôles
        users_queryset = User.objects.filter(
            role__in=['manager', 'superviseur', 'technicien']
        ).order_by('first_name', 'last_name')

        self.fields['responsable_site'].queryset = users_queryset
        self.fields['chef_projet'].queryset = users_queryset

        # Rendre certains champs obligatoires
        self.fields['code_station'].required = True
        self.fields['libelle'].required = True
        self.fields['type_de_traitement'].required = True
        self.fields['capacite_en_lps'].required = True
        self.fields['region'].required = True
        self.fields['province'].required = True

    def clean_code_station(self):
        """Validation du code station"""
        code = self.cleaned_data.get('code_station')
        if code:
            code = code.upper().strip()

            # Vérifier l'unicité
            qs = Site.objects.filter(code_station=code)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)

            if qs.exists():
                raise ValidationError("Ce code de station existe déjà.")

        return code

    def clean_capacite_en_lps(self):
        """Validation de la capacité"""
        capacite = self.cleaned_data.get('capacite_en_lps')
        if capacite is not None and capacite <= 0:
            raise ValidationError("La capacité doit être positive.")
        return capacite

    def clean_avancement(self):
        """Validation de l'avancement"""
        avancement = self.cleaned_data.get('avancement')
        if avancement is not None:
            if avancement < 0 or avancement > 100:
                raise ValidationError("L'avancement doit être entre 0 et 100%.")
        return avancement
    
    def clean(self):
        """Validation globale du formulaire"""
        cleaned_data = super().clean()

        # Validation des dates de phases
        phases_dates = [
            ('gc_debut', 'gc_fin', 'Génie Civil'),
            ('raccordement_eb_debut', 'raccordement_eb_fin', 'Raccordement EB'),
            ('hydraulique_interne_debut', 'hydraulique_interne_fin', 'Hydraulique interne'),
            ('raccordement_et_debut', 'raccordement_et_fin', 'Raccordement ET'),
            ('rejet_debut', 'rejet_fin', 'Rejet'),
            ('raccord_elec_debut', 'raccord_elec_fin', 'Raccordement Électrique'),
            ('mise_en_service_debut', 'mise_en_service_fin', 'Mise en service'),
        ]

        for debut_field, fin_field, phase_name in phases_dates:
            date_debut = cleaned_data.get(debut_field)
            date_fin = cleaned_data.get(fin_field)

            if date_debut and date_fin and date_debut >= date_fin:
                raise ValidationError(
                    f"La date de fin de {phase_name} doit être après la date de début."
                )

        # Validation des dates contractuelles
        date_fin_contractuelle = cleaned_data.get('date_de_fin_contractuelle')
        date_fin_prevue = cleaned_data.get('date_de_fin_prevue')

        if date_fin_contractuelle and date_fin_prevue:
            if date_fin_prevue > date_fin_contractuelle:
                depassement = (date_fin_prevue - date_fin_contractuelle).days
                cleaned_data['depassement'] = depassement

        # Validation des montants financiers
        budget = cleaned_data.get('budget_previsionnel')
        facture = cleaned_data.get('montant_facture')
        paye = cleaned_data.get('montant_paye')

        if facture and paye and paye > facture:
            raise ValidationError("Le montant payé ne peut pas être supérieur au montant facturé.")

        if budget and facture and facture > budget * 1.5:
            raise ValidationError("Le montant facturé semble très élevé par rapport au budget prévisionnel.")

        # Validation des dates contractuelles
        date_debut_contractuelle = cleaned_data.get('date_debut_contractuelle')
        date_fin_contractuelle_old = cleaned_data.get('date_fin_contractuelle')
        date_debut_effective = cleaned_data.get('date_debut_effective')
        date_fin_effective = cleaned_data.get('date_fin_effective')

        if date_debut_contractuelle and date_fin_contractuelle_old:
            if date_debut_contractuelle >= date_fin_contractuelle_old:
                raise ValidationError("La date de fin contractuelle doit être après la date de début.")

        if date_debut_effective and date_fin_effective:
            if date_debut_effective >= date_fin_effective:
                raise ValidationError("La date de fin effective doit être après la date de début effective.")

        return cleaned_data


class SiteFilterForm(forms.Form):
    """
    Formulaire de filtrage pour la liste des sites
    """
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'input-search',
            'placeholder': 'Rechercher...'
        })
    )
    
    statut = forms.ChoiceField(
        required=False,
        choices=[('', 'Tous les statuts')] + Site.Statut.choices,
        widget=forms.Select(attrs={'class': 'input-select'})
    )

    type_de_traitement = forms.ChoiceField(
        required=False,
        choices=[('', 'Tous les types')] + Site.TypeTraitement.choices,
        widget=forms.Select(attrs={'class': 'input-select'})
    )
    
    region = forms.ChoiceField(
        required=False,
        widget=forms.Select(attrs={'class': 'input-select'})
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Choix dynamiques pour les régions
        regions = Site.objects.values_list('region', flat=True).distinct().order_by('region')
        region_choices = [('', 'Toutes les régions')] + [(r, r) for r in regions if r]
        self.fields['region'].choices = region_choices

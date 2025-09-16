from django import forms
from django.contrib.auth import get_user_model
from .models import Task, TaskCategory
from sites.models import Site

User = get_user_model()


class TaskForm(forms.ModelForm):
    """
    Formulaire pour créer/modifier une tâche
    """
    
    class Meta:
        model = Task
        fields = [
            'titre', 'description', 'site', 'categorie', 'assignee',
            'priorite', 'date_echeance', 'date_debut', 'avancement',
            'temps_estime'
        ]
        widgets = {
            'titre': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent',
                'placeholder': 'Titre de la tâche'
            }),
            'description': forms.Textarea(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent',
                'rows': 4,
                'placeholder': 'Description détaillée de la tâche'
            }),
            'site': forms.Select(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent'
            }),
            'categorie': forms.Select(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent'
            }),
            'assignee': forms.Select(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent'
            }),
            'priorite': forms.Select(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent'
            }),
            'date_echeance': forms.DateInput(attrs={
                'type': 'date',
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent'
            }),
            'date_debut': forms.DateTimeInput(attrs={
                'type': 'datetime-local',
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent'
            }),
            'avancement': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent',
                'min': 0,
                'max': 100,
                'step': 5
            }),
            'temps_estime': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent',
                'placeholder': 'Ex: 2 jours, 8 heures, 30 minutes'
            })
        }
    
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # Personnaliser les querysets
        self.fields['site'].queryset = Site.objects.all().order_by('libelle')
        self.fields['site'].empty_label = "Sélectionner un site"
        
        self.fields['categorie'].queryset = TaskCategory.objects.all().order_by('ordre', 'nom')
        self.fields['categorie'].empty_label = "Sélectionner une catégorie"
        
        self.fields['assignee'].queryset = User.objects.filter(is_active=True).order_by('first_name', 'last_name')
        self.fields['assignee'].empty_label = "Assigner à"
        
        # Définir l'utilisateur créateur si nouveau
        if not self.instance.pk and user:
            self.instance.created_by = user


class TaskFilterForm(forms.Form):
    """
    Formulaire de filtrage des tâches
    """
    
    site = forms.ModelChoiceField(
        queryset=Site.objects.all(),
        required=False,
        empty_label="Tous les sites",
        widget=forms.Select(attrs={
            'class': 'px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent'
        })
    )
    
    assignee = forms.ModelChoiceField(
        queryset=User.objects.filter(is_active=True),
        required=False,
        empty_label="Tous les assignés",
        widget=forms.Select(attrs={
            'class': 'px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent'
        })
    )
    
    categorie = forms.ModelChoiceField(
        queryset=TaskCategory.objects.all(),
        required=False,
        empty_label="Toutes les catégories",
        widget=forms.Select(attrs={
            'class': 'px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent'
        })
    )
    
    priorite = forms.ChoiceField(
        choices=[('', 'Toutes les priorités')] + Task.Priorite.choices,
        required=False,
        widget=forms.Select(attrs={
            'class': 'px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent'
        })
    )
    
    statut = forms.ChoiceField(
        choices=[('', 'Tous les statuts')] + Task.Statut.choices,
        required=False,
        widget=forms.Select(attrs={
            'class': 'px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent'
        })
    )
    
    my_tasks = forms.BooleanField(
        required=False,
        label="Mes tâches uniquement",
        widget=forms.CheckboxInput(attrs={
            'class': 'rounded border-gray-300 text-blue-600 focus:ring-blue-500'
        })
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Ordonner les querysets
        self.fields['site'].queryset = Site.objects.all().order_by('libelle')
        self.fields['assignee'].queryset = User.objects.filter(is_active=True).order_by('first_name', 'last_name')
        self.fields['categorie'].queryset = TaskCategory.objects.all().order_by('ordre', 'nom')


class TaskQuickCreateForm(forms.ModelForm):
    """
    Formulaire rapide pour créer une tâche depuis le Kanban
    """
    
    class Meta:
        model = Task
        fields = ['titre', 'site', 'assignee', 'priorite']
        widgets = {
            'titre': forms.TextInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent',
                'placeholder': 'Titre de la tâche'
            }),
            'site': forms.Select(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent'
            }),
            'assignee': forms.Select(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent'
            }),
            'priorite': forms.Select(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent'
            })
        }
    
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # Personnaliser les querysets
        self.fields['site'].queryset = Site.objects.all().order_by('libelle')
        self.fields['site'].empty_label = "Sélectionner un site"
        
        self.fields['assignee'].queryset = User.objects.filter(is_active=True).order_by('first_name', 'last_name')
        self.fields['assignee'].empty_label = "Assigner à"
        
        # Définir l'utilisateur créateur
        if user:
            self.instance.created_by = user
            # Par défaut, assigner à soi-même
            self.fields['assignee'].initial = user

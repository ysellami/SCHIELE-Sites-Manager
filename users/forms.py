from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm, AuthenticationForm
from django.contrib.auth import authenticate
from django.utils.translation import gettext_lazy as _
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Row, Column, Submit, HTML
from .models import User


class CustomUserCreationForm(UserCreationForm):
    """
    Formulaire de création d'utilisateur personnalisé
    """
    email = forms.EmailField(
        label=_('Adresse email'),
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'exemple@onee.ma'
        })
    )
    full_name = forms.CharField(
        label=_('Nom complet'),
        max_length=255,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Nom complet'
        })
    )
    role = forms.ChoiceField(
        label=_('Rôle'),
        choices=User.Role.choices,
        required=True,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    department = forms.CharField(
        label=_('Département'),
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Département'
        })
    )
    region = forms.CharField(
        label=_('Région'),
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Région'
        })
    )

    class Meta:
        model = User
        fields = ('email', 'full_name', 'role', 'department', 'region', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.layout = Layout(
            Row(
                Column('email', css_class='form-group col-md-6 mb-0'),
                Column('full_name', css_class='form-group col-md-6 mb-0'),
                css_class='form-row'
            ),
            Row(
                Column('role', css_class='form-group col-md-4 mb-0'),
                Column('department', css_class='form-group col-md-4 mb-0'),
                Column('region', css_class='form-group col-md-4 mb-0'),
                css_class='form-row'
            ),
            Row(
                Column('password1', css_class='form-group col-md-6 mb-0'),
                Column('password2', css_class='form-group col-md-6 mb-0'),
                css_class='form-row'
            ),
            Submit('submit', _('Créer l\'utilisateur'), css_class='btn btn-primary')
        )

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.username = self.cleaned_data['email']  # Utiliser email comme username
        if commit:
            user.save()
        return user


class CustomUserChangeForm(UserChangeForm):
    """
    Formulaire de modification d'utilisateur personnalisé
    """
    class Meta:
        model = User
        fields = ('email', 'full_name', 'role', 'department', 'region', 'is_active', 'is_staff')


class CustomAuthenticationForm(AuthenticationForm):
    """
    Formulaire de connexion personnalisé utilisant l'email
    """
    username = forms.EmailField(
        label=_('Adresse email'),
        widget=forms.EmailInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'votre.email@onee.ma',
            'autofocus': True
        })
    )
    password = forms.CharField(
        label=_('Mot de passe'),
        strip=False,
        widget=forms.PasswordInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'Mot de passe'
        })
    )
    remember_me = forms.BooleanField(
        label=_('Se souvenir de moi'),
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_class = 'needs-validation'
        self.helper.form_novalidate = True
        self.helper.layout = Layout(
            'username',
            'password',
            'remember_me',
            HTML('<div class="d-grid gap-2">'),
            Submit('submit', _('Se connecter'), css_class='btn btn-primary btn-lg'),
            HTML('</div>'),
        )

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if username:
            username = username.lower()
        return username


class UserProfileForm(forms.ModelForm):
    """
    Formulaire de profil utilisateur
    """
    class Meta:
        model = User
        fields = ('full_name', 'email', 'phone', 'department', 'region')
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'department': forms.TextInput(attrs={'class': 'form-control'}),
            'region': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.layout = Layout(
            Row(
                Column('full_name', css_class='form-group col-md-6 mb-0'),
                Column('email', css_class='form-group col-md-6 mb-0'),
                css_class='form-row'
            ),
            Row(
                Column('phone', css_class='form-group col-md-4 mb-0'),
                Column('department', css_class='form-group col-md-4 mb-0'),
                Column('region', css_class='form-group col-md-4 mb-0'),
                css_class='form-row'
            ),
            Submit('submit', _('Mettre à jour le profil'), css_class='btn btn-primary')
        )


class PasswordChangeForm(forms.Form):
    """
    Formulaire de changement de mot de passe
    """
    old_password = forms.CharField(
        label=_('Mot de passe actuel'),
        widget=forms.PasswordInput(attrs={'class': 'form-control'})
    )
    new_password1 = forms.CharField(
        label=_('Nouveau mot de passe'),
        widget=forms.PasswordInput(attrs={'class': 'form-control'})
    )
    new_password2 = forms.CharField(
        label=_('Confirmer le nouveau mot de passe'),
        widget=forms.PasswordInput(attrs={'class': 'form-control'})
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.layout = Layout(
            'old_password',
            'new_password1',
            'new_password2',
            Submit('submit', _('Changer le mot de passe'), css_class='btn btn-primary')
        )

    def clean_old_password(self):
        old_password = self.cleaned_data.get('old_password')
        if not self.user.check_password(old_password):
            raise forms.ValidationError(_('Mot de passe actuel incorrect.'))
        return old_password

    def clean_new_password2(self):
        password1 = self.cleaned_data.get('new_password1')
        password2 = self.cleaned_data.get('new_password2')
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError(_('Les deux mots de passe ne correspondent pas.'))
        return password2

    def save(self):
        password = self.cleaned_data['new_password1']
        self.user.set_password(password)
        self.user.save()
        return self.user

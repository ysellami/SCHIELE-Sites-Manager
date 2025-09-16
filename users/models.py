from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils.translation import gettext_lazy as _


class UserManager(BaseUserManager):
    """
    Manager personnalisé pour le modèle User utilisant l'email comme identifiant
    """

    def create_user(self, email, password=None, **extra_fields):
        """
        Créer et sauvegarder un utilisateur avec l'email et le mot de passe donnés
        """
        if not email:
            raise ValueError(_('L\'adresse email doit être fournie'))

        email = self.normalize_email(email)
        user = self.model(email=email, username=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        """
        Créer et sauvegarder un superutilisateur avec l'email et le mot de passe donnés
        """
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', 'manager')

        if extra_fields.get('is_staff') is not True:
            raise ValueError(_('Le superutilisateur doit avoir is_staff=True.'))
        if extra_fields.get('is_superuser') is not True:
            raise ValueError(_('Le superutilisateur doit avoir is_superuser=True.'))

        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    """
    Modèle utilisateur étendu avec rôles et informations supplémentaires
    """

    class Role(models.TextChoices):
        MANAGER = 'manager', _('Manager')
        SUPERVISEUR = 'superviseur', _('Superviseur')
        TECHNICIEN = 'technicien', _('Technicien')
        VIEWER = 'viewer', _('Viewer')

    # Utiliser email comme identifiant unique au lieu du username
    email = models.EmailField(_('email address'), unique=True)
    username = models.CharField(
        _('username'),
        max_length=150,
        unique=False,  # On n'utilise plus username comme identifiant unique
        blank=True,
        null=True,
    )

    # Informations personnelles
    full_name = models.CharField(_('nom complet'), max_length=255, blank=True)
    phone = models.CharField(_('téléphone'), max_length=20, blank=True)

    # Rôle et permissions
    role = models.CharField(
        _('rôle'),
        max_length=20,
        choices=Role.choices,
        default=Role.VIEWER,
    )

    # Informations organisationnelles
    department = models.CharField(_('département'), max_length=100, blank=True)
    region = models.CharField(_('région'), max_length=100, blank=True)

    # Paramètres utilisateur
    is_2fa_enabled = models.BooleanField(_('2FA activé'), default=False)
    last_login_ip = models.GenericIPAddressField(_('dernière IP de connexion'), blank=True, null=True)

    # Métadonnées
    created_at = models.DateTimeField(_('créé le'), auto_now_add=True)
    updated_at = models.DateTimeField(_('modifié le'), auto_now=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['full_name']

    objects = UserManager()

    class Meta:
        verbose_name = _('Utilisateur')
        verbose_name_plural = _('Utilisateurs')
        ordering = ['full_name', 'email']

    def __str__(self):
        return self.full_name or self.email

    def get_full_name(self):
        return self.full_name or f"{self.first_name} {self.last_name}".strip()

    def get_short_name(self):
        return self.full_name.split()[0] if self.full_name else self.email.split('@')[0]

    @property
    def is_manager(self):
        return self.role == self.Role.MANAGER

    @property
    def is_superviseur(self):
        return self.role == self.Role.SUPERVISEUR

    @property
    def is_technicien(self):
        return self.role == self.Role.TECHNICIEN

    @property
    def is_viewer(self):
        return self.role == self.Role.VIEWER

    def has_role_permission(self, required_roles):
        """
        Vérifie si l'utilisateur a l'un des rôles requis
        """
        if isinstance(required_roles, str):
            required_roles = [required_roles]
        return self.role in required_roles

    def can_manage_sites(self):
        """Peut créer, modifier, supprimer des sites"""
        return self.role in [self.Role.MANAGER]

    def can_edit_sites(self):
        """Peut modifier des sites"""
        return self.role in [self.Role.MANAGER, self.Role.SUPERVISEUR]

    def can_view_sites(self):
        """Peut voir des sites"""
        return True  # Tous les utilisateurs peuvent voir les sites

    def can_manage_tasks(self):
        """Peut créer, modifier, supprimer des tâches"""
        return self.role in [self.Role.MANAGER, self.Role.SUPERVISEUR]

    def can_edit_tasks(self):
        """Peut modifier des tâches"""
        return self.role in [self.Role.MANAGER, self.Role.SUPERVISEUR, self.Role.TECHNICIEN]

    def can_manage_finance(self):
        """Peut gérer les données financières"""
        return self.role in [self.Role.MANAGER, self.Role.SUPERVISEUR]

    def can_export_data(self):
        """Peut exporter des données"""
        return self.role in [self.Role.MANAGER, self.Role.SUPERVISEUR]

    def can_configure_system(self):
        """Peut configurer le système"""
        return self.role == self.Role.MANAGER

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _
from .models import User
from .forms import CustomUserCreationForm, CustomUserChangeForm


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """
    Administration personnalisée pour le modèle User
    """
    form = CustomUserChangeForm
    add_form = CustomUserCreationForm

    list_display = ('email', 'full_name', 'role', 'department', 'region', 'is_active', 'is_staff', 'last_login')
    list_filter = ('role', 'department', 'region', 'is_active', 'is_staff', 'is_superuser', 'created_at')
    search_fields = ('email', 'full_name', 'department', 'region')
    ordering = ('email',)
    filter_horizontal = ('groups', 'user_permissions')

    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        (_('Informations personnelles'), {
            'fields': ('full_name', 'first_name', 'last_name', 'phone')
        }),
        (_('Rôle et organisation'), {
            'fields': ('role', 'department', 'region')
        }),
        (_('Permissions'), {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
            'classes': ('collapse',)
        }),
        (_('Sécurité'), {
            'fields': ('is_2fa_enabled', 'last_login_ip'),
            'classes': ('collapse',)
        }),
        (_('Dates importantes'), {
            'fields': ('last_login', 'date_joined', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'full_name', 'role', 'department', 'region', 'password1', 'password2'),
        }),
    )

    readonly_fields = ('created_at', 'updated_at', 'last_login', 'date_joined')

    def get_readonly_fields(self, request, obj=None):
        readonly_fields = list(self.readonly_fields)
        if obj:  # Editing an existing object
            readonly_fields.append('email')  # Email ne peut pas être modifié après création
        return readonly_fields

    def has_delete_permission(self, request, obj=None):
        # Seuls les managers peuvent supprimer des utilisateurs
        if request.user.is_superuser:
            return True
        return hasattr(request.user, 'is_manager') and request.user.is_manager

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        # Les managers peuvent voir tous les utilisateurs
        if hasattr(request.user, 'is_manager') and request.user.is_manager:
            return qs
        # Les autres ne voient que leur propre profil
        return qs.filter(id=request.user.id)

from functools import wraps
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.contrib import messages
from django.utils.translation import gettext_lazy as _


def role_required(allowed_roles):
    """
    Décorateur pour vérifier que l'utilisateur a un rôle autorisé
    
    Usage:
    @role_required(['manager', 'superviseur'])
    def my_view(request):
        ...
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped_view(request, *args, **kwargs):
            if not hasattr(request.user, 'role'):
                messages.error(request, _('Accès refusé: rôle non défini.'))
                return redirect('dashboard')
            
            if request.user.role not in allowed_roles:
                messages.error(request, _('Accès refusé: permissions insuffisantes.'))
                return redirect('dashboard')
            
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator


def manager_required(view_func):
    """
    Décorateur pour les vues réservées aux managers
    """
    return role_required(['manager'])(view_func)


def supervisor_required(view_func):
    """
    Décorateur pour les vues réservées aux superviseurs et managers
    """
    return role_required(['manager', 'superviseur'])(view_func)


def staff_required(view_func):
    """
    Décorateur pour les vues réservées au personnel (tous sauf viewer)
    """
    return role_required(['manager', 'superviseur', 'technicien'])(view_func)

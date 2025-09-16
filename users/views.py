from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.views.generic import CreateView, UpdateView, DetailView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.urls import reverse_lazy
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
import json

from .models import User
from .forms import (
    CustomAuthenticationForm,
    CustomUserCreationForm,
    UserProfileForm,
    PasswordChangeForm
)


def login_view(request):
    """
    Vue de connexion personnalisée
    """
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = CustomAuthenticationForm(request, data=request.POST)
        if form.is_valid():
            email = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            remember_me = form.cleaned_data.get('remember_me')

            user = authenticate(request, username=email, password=password)
            if user is not None:
                login(request, user)

                # Gérer "Se souvenir de moi"
                if not remember_me:
                    request.session.set_expiry(0)  # Session expire à la fermeture du navigateur

                # Enregistrer l'IP de connexion
                user.last_login_ip = get_client_ip(request)
                user.save(update_fields=['last_login_ip'])

                messages.success(request, _('Connexion réussie. Bienvenue {}!').format(user.get_short_name()))

                # Redirection selon le rôle
                next_url = request.GET.get('next', 'dashboard')
                return redirect(next_url)
            else:
                messages.error(request, _('Email ou mot de passe incorrect.'))
    else:
        form = CustomAuthenticationForm()

    return render(request, 'users/login.html', {'form': form})


def logout_view(request):
    """
    Vue de déconnexion
    """
    logout(request)
    messages.info(request, _('Vous avez été déconnecté avec succès.'))
    return redirect('login')


@login_required
def profile_view(request):
    """
    Vue du profil utilisateur
    """
    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, _('Profil mis à jour avec succès.'))
            return redirect('profile')
    else:
        form = UserProfileForm(instance=request.user)

    return render(request, 'users/profile.html', {'form': form})


@login_required
def change_password_view(request):
    """
    Vue de changement de mot de passe
    """
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, _('Mot de passe changé avec succès.'))
            return redirect('profile')
    else:
        form = PasswordChangeForm(request.user)

    return render(request, 'users/change_password.html', {'form': form})


class UserCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    """
    Vue de création d'utilisateur (réservée aux managers)
    """
    model = User
    form_class = CustomUserCreationForm
    template_name = 'users/user_create.html'
    success_url = reverse_lazy('user_list')

    def test_func(self):
        return self.request.user.can_configure_system()

    def form_valid(self, form):
        messages.success(self.request, _('Utilisateur créé avec succès.'))
        return super().form_valid(form)


class UserDetailView(LoginRequiredMixin, DetailView):
    """
    Vue de détail d'un utilisateur
    """
    model = User
    template_name = 'users/user_detail.html'
    context_object_name = 'user_obj'

    def get_queryset(self):
        if self.request.user.can_configure_system():
            return User.objects.all()
        return User.objects.filter(id=self.request.user.id)


@login_required
@require_http_methods(["GET"])
def user_list_api(request):
    """
    API pour la liste des utilisateurs (pour les sélecteurs)
    """
    if not request.user.can_manage_tasks():
        return JsonResponse({'error': 'Permission denied'}, status=403)

    search = request.GET.get('search', '')
    users = User.objects.filter(is_active=True)

    if search:
        users = users.filter(
            models.Q(full_name__icontains=search) |
            models.Q(email__icontains=search)
        )

    users_data = [
        {
            'id': user.id,
            'name': user.get_full_name(),
            'email': user.email,
            'role': user.get_role_display(),
            'department': user.department,
        }
        for user in users[:20]  # Limiter à 20 résultats
    ]

    return JsonResponse({'users': users_data})


def get_client_ip(request):
    """
    Obtenir l'adresse IP du client
    """
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


# Décorateur pour vérifier les permissions par rôle
def role_required(roles):
    """
    Décorateur pour vérifier que l'utilisateur a l'un des rôles requis
    """
    def decorator(view_func):
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')

            if isinstance(roles, str):
                required_roles = [roles]
            else:
                required_roles = roles

            if request.user.role not in required_roles:
                messages.error(request, _('Vous n\'avez pas les permissions nécessaires pour accéder à cette page.'))
                return redirect('dashboard')

            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator

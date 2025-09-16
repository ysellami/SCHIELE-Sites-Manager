from django.contrib import admin
from django.utils.html import format_html
from .models import CoucheCartographique, MarqueurPersonnalise


@admin.register(CoucheCartographique)
class CoucheCartographiqueAdmin(admin.ModelAdmin):
    list_display = [
        'nom', 'type_couche', 'couleur_badge', 'icone_display',
        'is_visible', 'zoom_min', 'zoom_max', 'created_at'
    ]
    list_filter = ['type_couche', 'is_visible', 'created_at']
    search_fields = ['nom', 'description']
    readonly_fields = ['created_at', 'updated_at']

    fieldsets = (
        ('Identification', {
            'fields': ('nom', 'description', 'type_couche')
        }),
        ('Affichage', {
            'fields': ('couleur', 'icone', 'opacite', 'is_visible')
        }),
        ('Zoom', {
            'fields': ('zoom_min', 'zoom_max')
        }),
        ('Données', {
            'fields': ('source_donnees', 'url_service'),
            'classes': ('collapse',)
        }),
        ('Métadonnées', {
            'fields': ('created_at', 'updated_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )

    def couleur_badge(self, obj):
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; border-radius: 12px;">{}</span>',
            obj.couleur,
            obj.nom
        )
    couleur_badge.short_description = 'Couleur'

    def icone_display(self, obj):
        return format_html('<i class="{}"></i>', obj.icone)
    icone_display.short_description = 'Icône'

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(MarqueurPersonnalise)
class MarqueurPersonnaliseAdmin(admin.ModelAdmin):
    list_display = [
        'titre', 'type_marqueur', 'site', 'couche',
        'latitude', 'longitude', 'is_visible', 'is_currently_visible_badge'
    ]
    list_filter = [
        'type_marqueur', 'couche', 'is_visible', 'created_at',
        'site__region'
    ]
    search_fields = ['titre', 'description', 'site__code_site', 'site__libelle']
    readonly_fields = ['created_at', 'updated_at', 'is_currently_visible']

    fieldsets = (
        ('Identification', {
            'fields': ('titre', 'description', 'type_marqueur')
        }),
        ('Position', {
            'fields': ('latitude', 'longitude', 'site', 'couche')
        }),
        ('Affichage', {
            'fields': ('couleur', 'icone', 'is_visible')
        }),
        ('Visibilité temporelle', {
            'fields': ('date_debut', 'date_fin', 'is_currently_visible'),
            'classes': ('collapse',)
        }),
        ('Métadonnées', {
            'fields': ('created_at', 'updated_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )

    def is_currently_visible_badge(self, obj):
        if obj.is_currently_visible:
            return format_html('<span style="color: #10b981; font-weight: bold;">✅ Visible</span>')
        return format_html('<span style="color: #6b7280;">❌ Masqué</span>')
    is_currently_visible_badge.short_description = 'Actuellement visible'

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

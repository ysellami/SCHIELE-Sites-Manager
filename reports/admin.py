from django.contrib import admin
from django.utils.html import format_html
from .models import TypeRapport, Rapport


@admin.register(TypeRapport)
class TypeRapportAdmin(admin.ModelAdmin):
    list_display = ['nom', 'template_name', 'created_at']
    search_fields = ['nom', 'description', 'template_name']
    ordering = ['nom']


@admin.register(Rapport)
class RapportAdmin(admin.ModelAdmin):
    list_display = [
        'titre', 'type_rapport', 'format_rapport', 'statut_badge',
        'nombre_enregistrements', 'taille_lisible', 'date_generation', 'generated_by'
    ]
    list_filter = [
        'statut', 'format_rapport', 'type_rapport', 'date_generation'
    ]
    search_fields = ['titre', 'type_rapport__nom']
    readonly_fields = [
        'date_generation', 'date_completion', 'duree_generation',
        'taille_lisible', 'taille_fichier'
    ]
    filter_horizontal = ['sites_inclus']

    fieldsets = (
        ('Identification', {
            'fields': ('titre', 'type_rapport', 'format_rapport')
        }),
        ('Configuration', {
            'fields': ('parametres',),
            'classes': ('collapse',)
        }),
        ('Filtres', {
            'fields': ('sites_inclus', 'date_debut', 'date_fin')
        }),
        ('Statut et Résultat', {
            'fields': (
                'statut', 'fichier_resultat', 'message_erreur',
                'nombre_enregistrements', 'taille_fichier', 'taille_lisible'
            )
        }),
        ('Métadonnées', {
            'fields': (
                'date_generation', 'date_completion', 'duree_generation', 'generated_by'
            ),
            'classes': ('collapse',)
        }),
    )

    def statut_badge(self, obj):
        color = obj.get_statut_color()
        colors_map = {
            'blue': '#3b82f6', 'green': '#10b981', 'red': '#ef4444', 'gray': '#6b7280'
        }
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; border-radius: 12px;">{}</span>',
            colors_map.get(color, '#6b7280'),
            obj.get_statut_display()
        )
    statut_badge.short_description = 'Statut'

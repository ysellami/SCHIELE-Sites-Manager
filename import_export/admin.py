from django.contrib import admin
from django.utils.html import format_html
from .models import FormatImportExport, ImportExportSession

# Seuls les modèles essentiels sont conservés :
# - FormatImportExport : Configuration des formats supportés
# - ImportExportSession : Historique unifié des opérations


@admin.register(FormatImportExport)
class FormatImportExportAdmin(admin.ModelAdmin):
    list_display = [
        'nom', 'type_format', 'extension', 'supports_import',
        'supports_export', 'created_at'
    ]
    list_filter = ['type_format', 'supports_import', 'supports_export', 'created_at']
    search_fields = ['nom', 'extension', 'mime_type']


@admin.register(ImportExportSession)
class ImportExportSessionAdmin(admin.ModelAdmin):
    list_display = [
        'nom', 'type_operation', 'type_donnees', 'statut_badge',
        'progression_bar', 'nb_lignes_importees', 'nb_erreurs',
        'taux_reussite_display', 'date_creation'
    ]
    list_filter = [
        'type_operation', 'statut', 'type_donnees', 'date_creation'
    ]
    search_fields = ['nom', 'description', 'uuid']
    readonly_fields = [
        'uuid', 'date_creation', 'date_debut', 'date_fin',
        'duree_execution', 'taux_reussite', 'ancien_id', 'ancien_type'
    ]
    filter_horizontal = ['sites_inclus']

    fieldsets = (
        ('Identification', {
            'fields': ('uuid', 'nom', 'description', 'type_operation', 'type_donnees')
        }),
        ('Fichiers', {
            'fields': ('fichier_source', 'fichier_resultat', 'fichier_erreurs')
        }),
        ('Statut', {
            'fields': ('statut', 'progression')
        }),
        ('Statistiques', {
            'fields': (
                'nb_lignes_total', 'nb_lignes_traitees',
                'nb_lignes_importees', 'nb_erreurs', 'nb_avertissements',
                'taux_reussite'
            )
        }),
        ('Configuration', {
            'fields': ('parametres', 'filtres', 'sites_inclus'),
            'classes': ('collapse',)
        }),
        ('Rapports', {
            'fields': ('rapport_analyse', 'rapport_validation', 'rapport_execution', 'log_operation', 'message_erreur'),
            'classes': ('collapse',)
        }),
        ('Métadonnées', {
            'fields': (
                'date_creation', 'date_debut', 'date_fin', 'date_expiration',
                'duree_execution', 'utilisateur', 'ancien_id', 'ancien_type'
            ),
            'classes': ('collapse',)
        }),
    )

    def statut_badge(self, obj):
        color = obj.status_color
        colors_map = {
            'gray': '#6b7280', 'blue': '#3b82f6', 'green': '#10b981',
            'red': '#ef4444', 'yellow': '#f59e0b', 'orange': '#f97316', 'purple': '#8b5cf6'
        }
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; border-radius: 12px;">{}</span>',
            colors_map.get(color, '#6b7280'),
            obj.get_statut_display()
        )
    statut_badge.short_description = 'Statut'

    def progression_bar(self, obj):
        color = '#10b981' if obj.progression >= 100 else '#3b82f6'
        return format_html(
            '<div style="width: 100px; background-color: #e5e7eb; border-radius: 10px; overflow: hidden;">'
            '<div style="width: {}%; background-color: {}; height: 20px; text-align: center; color: white; font-size: 12px; line-height: 20px;">'
            '{}%</div></div>',
            obj.progression,
            color,
            obj.progression
        )
    progression_bar.short_description = 'Progression'

    def taux_reussite_display(self, obj):
        return f"{obj.taux_reussite:.1f}%"
    taux_reussite_display.short_description = 'Taux de réussite'


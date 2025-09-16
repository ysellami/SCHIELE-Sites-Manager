from django.contrib import admin
from django.utils.html import format_html
from .models import FormatImportExport, ImportJob, ExportJob


@admin.register(FormatImportExport)
class FormatImportExportAdmin(admin.ModelAdmin):
    list_display = [
        'nom', 'type_format', 'extension', 'supports_import',
        'supports_export', 'created_at'
    ]
    list_filter = ['type_format', 'supports_import', 'supports_export', 'created_at']
    search_fields = ['nom', 'extension', 'mime_type']


@admin.register(ImportJob)
class ImportJobAdmin(admin.ModelAdmin):
    list_display = [
        'nom', 'type_donnees', 'format_import', 'statut_badge',
        'progression_bar', 'nombre_lignes_importees', 'nombre_erreurs',
        'taux_reussite_display', 'date_creation'
    ]
    list_filter = [
        'statut', 'type_donnees', 'format_import', 'date_creation'
    ]
    search_fields = ['nom', 'description']
    readonly_fields = [
        'taille_fichier', 'date_creation', 'date_debut', 'date_fin',
        'duree_traitement', 'taux_reussite', 'taux_erreur'
    ]

    fieldsets = (
        ('Identification', {
            'fields': ('nom', 'description', 'type_donnees', 'format_import')
        }),
        ('Fichier', {
            'fields': ('fichier_source', 'taille_fichier')
        }),
        ('Statut', {
            'fields': ('statut', 'progression')
        }),
        ('Résultats', {
            'fields': (
                'nombre_lignes_total', 'nombre_lignes_traitees',
                'nombre_lignes_importees', 'nombre_erreurs',
                'taux_reussite', 'taux_erreur'
            )
        }),
        ('Messages', {
            'fields': ('message_erreur', 'log_import', 'fichier_erreurs'),
            'classes': ('collapse',)
        }),
        ('Métadonnées', {
            'fields': (
                'date_creation', 'date_debut', 'date_fin',
                'duree_traitement', 'created_by'
            ),
            'classes': ('collapse',)
        }),
    )

    def statut_badge(self, obj):
        color = obj.get_statut_color()
        colors_map = {
            'gray': '#6b7280', 'blue': '#3b82f6', 'green': '#10b981',
            'red': '#ef4444', 'yellow': '#f59e0b'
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


@admin.register(ExportJob)
class ExportJobAdmin(admin.ModelAdmin):
    list_display = [
        'nom', 'type_donnees', 'format_export', 'statut_badge',
        'progression_bar', 'nombre_enregistrements', 'taille_lisible',
        'date_creation'
    ]
    list_filter = [
        'statut', 'type_donnees', 'format_export', 'date_creation'
    ]
    search_fields = ['nom', 'description']
    readonly_fields = [
        'taille_fichier', 'date_creation', 'date_debut_traitement',
        'date_fin_traitement', 'duree_traitement', 'is_expired', 'taille_lisible'
    ]
    filter_horizontal = ['sites_inclus']

    fieldsets = (
        ('Identification', {
            'fields': ('nom', 'description', 'type_donnees', 'format_export')
        }),
        ('Filtres', {
            'fields': ('filtres', 'sites_inclus', 'date_debut', 'date_fin'),
            'classes': ('collapse',)
        }),
        ('Statut', {
            'fields': ('statut', 'progression')
        }),
        ('Résultats', {
            'fields': (
                'fichier_resultat', 'taille_fichier', 'taille_lisible',
                'nombre_enregistrements'
            )
        }),
        ('Messages', {
            'fields': ('message_erreur', 'log_export'),
            'classes': ('collapse',)
        }),
        ('Métadonnées', {
            'fields': (
                'date_creation', 'date_debut_traitement', 'date_fin_traitement',
                'date_expiration', 'duree_traitement', 'is_expired', 'created_by'
            ),
            'classes': ('collapse',)
        }),
    )

    def statut_badge(self, obj):
        color = obj.get_statut_color()
        colors_map = {
            'gray': '#6b7280', 'blue': '#3b82f6', 'green': '#10b981',
            'red': '#ef4444', 'yellow': '#f59e0b'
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

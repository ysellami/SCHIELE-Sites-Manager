from django.contrib import admin
from django.utils.html import format_html
from .models import TypeDocument, Document


@admin.register(TypeDocument)
class TypeDocumentAdmin(admin.ModelAdmin):
    list_display = ['nom', 'icone_display', 'couleur_badge', 'created_at']
    search_fields = ['nom', 'description']
    ordering = ['nom']

    def icone_display(self, obj):
        return format_html('<i class="{}"></i>', obj.icone)
    icone_display.short_description = 'Icône'

    def couleur_badge(self, obj):
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; border-radius: 12px;">{}</span>',
            obj.couleur,
            obj.nom
        )
    couleur_badge.short_description = 'Couleur'


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = [
        'titre', 'site', 'type_document', 'statut_badge',
        'nom_fichier', 'taille_lisible', 'date_creation', 'is_public'
    ]
    list_filter = [
        'statut', 'type_document', 'is_public', 'date_creation',
        'date_validation', 'site__region'
    ]
    search_fields = ['titre', 'description', 'site__code_site', 'site__libelle']
    readonly_fields = [
        'date_creation', 'date_modification', 'taille_fichier',
        'nom_fichier', 'extension_fichier', 'taille_lisible'
    ]

    fieldsets = (
        ('Identification', {
            'fields': ('titre', 'description', 'site', 'type_document')
        }),
        ('Fichier', {
            'fields': (
                'fichier', 'taille_fichier', 'nom_fichier',
                'extension_fichier', 'taille_lisible'
            )
        }),
        ('Statut et Version', {
            'fields': ('statut', 'version', 'date_validation', 'validated_by')
        }),
        ('Contrôle d\'accès', {
            'fields': ('is_public',)
        }),
        ('Métadonnées', {
            'fields': ('date_creation', 'date_modification', 'created_by'),
            'classes': ('collapse',)
        }),
    )

    def statut_badge(self, obj):
        color = obj.get_statut_color()
        colors_map = {
            'gray': '#6b7280', 'blue': '#3b82f6', 'green': '#10b981', 'yellow': '#f59e0b'
        }
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; border-radius: 12px;">{}</span>',
            colors_map.get(color, '#6b7280'),
            obj.get_statut_display()
        )
    statut_badge.short_description = 'Statut'

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

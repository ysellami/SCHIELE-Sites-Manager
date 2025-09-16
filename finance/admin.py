from django.contrib import admin
from django.utils.html import format_html
from .models import Budget, Facture


@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    list_display = [
        'site', 'montant_total', 'montant_travaux', 'montant_equipements',
        'is_validated_badge', 'date_creation'
    ]
    list_filter = ['date_creation', 'date_validation', 'site__region']
    search_fields = ['site__code_site', 'site__libelle']
    readonly_fields = ['date_creation', 'is_validated']

    fieldsets = (
        ('Site', {
            'fields': ('site',)
        }),
        ('Montants', {
            'fields': (
                'montant_total', 'montant_travaux', 'montant_equipements',
                'montant_etudes', 'montant_divers'
            )
        }),
        ('Validation', {
            'fields': ('date_validation', 'validated_by', 'is_validated')
        }),
        ('Métadonnées', {
            'fields': ('date_creation', 'created_by'),
            'classes': ('collapse',)
        }),
    )

    def is_validated_badge(self, obj):
        if obj.is_validated:
            return format_html('<span style="color: #10b981; font-weight: bold;">✅ Validé</span>')
        return format_html('<span style="color: #f59e0b; font-weight: bold;">⏳ En attente</span>')
    is_validated_badge.short_description = 'Validation'

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(Facture)
class FactureAdmin(admin.ModelAdmin):
    list_display = [
        'numero', 'site', 'type_facture', 'statut_badge',
        'montant_ttc', 'date_emission', 'date_echeance', 'is_en_retard_badge'
    ]
    list_filter = [
        'type_facture', 'statut', 'date_emission', 'date_echeance',
        'site__region'
    ]
    search_fields = ['numero', 'site__code_site', 'site__libelle']
    readonly_fields = ['created_at', 'updated_at', 'montant_tva', 'montant_ttc', 'is_en_retard']

    fieldsets = (
        ('Identification', {
            'fields': ('numero', 'site', 'type_facture', 'statut')
        }),
        ('Montants', {
            'fields': ('montant_ht', 'taux_tva', 'montant_tva', 'montant_ttc')
        }),
        ('Dates', {
            'fields': ('date_emission', 'date_echeance', 'date_paiement', 'is_en_retard')
        }),
        ('Métadonnées', {
            'fields': ('created_at', 'updated_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )

    def statut_badge(self, obj):
        color = obj.get_statut_color()
        colors_map = {
            'gray': '#6b7280', 'blue': '#3b82f6', 'yellow': '#f59e0b',
            'green': '#10b981', 'red': '#ef4444'
        }
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; border-radius: 12px;">{}</span>',
            colors_map.get(color, '#6b7280'),
            obj.get_statut_display()
        )
    statut_badge.short_description = 'Statut'

    def is_en_retard_badge(self, obj):
        if obj.is_en_retard:
            return format_html('<span style="color: #ef4444; font-weight: bold;">⚠️ En retard</span>')
        return format_html('<span style="color: #10b981;">✅ À jour</span>')
    is_en_retard_badge.short_description = 'Paiement'

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

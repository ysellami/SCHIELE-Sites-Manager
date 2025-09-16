from django.contrib import admin
from django.utils.html import format_html
from .models import KPI, ValeurKPI, Dashboard, DashboardKPI


@admin.register(KPI)
class KPIAdmin(admin.ModelAdmin):
    list_display = [
        'nom', 'type_kpi', 'unite', 'objectif', 'couleur_badge',
        'icone_display', 'ordre', 'is_active'
    ]
    list_filter = ['type_kpi', 'is_active', 'created_at']
    search_fields = ['nom', 'description']
    list_editable = ['ordre', 'is_active']
    ordering = ['ordre', 'nom']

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


@admin.register(ValeurKPI)
class ValeurKPIAdmin(admin.ModelAdmin):
    list_display = [
        'kpi', 'valeur', 'site', 'date_mesure',
        'ecart_objectif', 'taux_atteinte_objectif', 'is_alerte_badge'
    ]
    list_filter = ['kpi', 'site', 'date_mesure', 'created_at']
    search_fields = ['kpi__nom', 'site__code_site', 'site__libelle']
    readonly_fields = [
        'created_at', 'ecart_objectif', 'taux_atteinte_objectif', 'is_alerte'
    ]

    def is_alerte_badge(self, obj):
        if obj.is_alerte:
            return format_html('<span style="color: #ef4444; font-weight: bold;">⚠️ Alerte</span>')
        return format_html('<span style="color: #10b981;">✅ Normal</span>')
    is_alerte_badge.short_description = 'Alerte'

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


class DashboardKPIInline(admin.TabularInline):
    model = DashboardKPI
    extra = 1


@admin.register(Dashboard)
class DashboardAdmin(admin.ModelAdmin):
    list_display = ['nom', 'owner', 'is_public', 'created_at', 'updated_at']
    list_filter = ['is_public', 'created_at', 'owner']
    search_fields = ['nom', 'description', 'owner__email']
    filter_horizontal = ['shared_with']
    inlines = [DashboardKPIInline]

    fieldsets = (
        ('Identification', {
            'fields': ('nom', 'description')
        }),
        ('Permissions', {
            'fields': ('owner', 'is_public', 'shared_with')
        }),
        ('Métadonnées', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    readonly_fields = ['created_at', 'updated_at']

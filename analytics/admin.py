from django.contrib import admin
from django.utils.html import format_html
from django.utils import timezone
from .models import DashboardKPI, KPICalculationLog


@admin.register(DashboardKPI)
class DashboardKPIAdmin(admin.ModelAdmin):
    """
    Administration des KPI du dashboard
    """
    list_display = [
        'kpi_type_display', 'value_display', 'last_calculated_display',
        'is_valid_badge', 'is_stale_badge', 'calculation_duration'
    ]
    list_filter = [
        'kpi_type', 'is_valid', 'last_calculated', 'created_at'
    ]
    search_fields = ['kpi_type']
    readonly_fields = [
        'kpi_type', 'last_calculated', 'calculation_duration',
        'created_at', 'updated_at'
    ]
    ordering = ['kpi_type']

    fieldsets = (
        ('KPI', {
            'fields': ('kpi_type', 'is_valid', 'error_message')
        }),
        ('Valeurs', {
            'fields': ('value_int', 'value_decimal', 'value_percentage')
        }),
        ('Métadonnées', {
            'fields': (
                'last_calculated', 'calculation_duration',
                'created_at', 'updated_at'
            ),
            'classes': ('collapse',)
        }),
    )

    def kpi_type_display(self, obj):
        return obj.get_kpi_type_display()
    kpi_type_display.short_description = 'Type de KPI'
    kpi_type_display.admin_order_field = 'kpi_type'

    def value_display(self, obj):
        return obj.get_display_value()
    value_display.short_description = 'Valeur'

    def last_calculated_display(self, obj):
        if obj.last_calculated:
            age = timezone.now() - obj.last_calculated
            if age.total_seconds() < 3600:  # Moins d'1 heure
                minutes = int(age.total_seconds() / 60)
                return format_html(
                    '<span style="color: #10b981;">Il y a {}min</span>',
                    minutes
                )
            elif age.total_seconds() < 86400:  # Moins d'1 jour
                hours = int(age.total_seconds() / 3600)
                return format_html(
                    '<span style="color: #f59e0b;">Il y a {}h</span>',
                    hours
                )
            else:
                days = int(age.total_seconds() / 86400)
                return format_html(
                    '<span style="color: #ef4444;">Il y a {}j</span>',
                    days
                )
        return format_html('<span style="color: #6b7280;">Jamais</span>')
    last_calculated_display.short_description = 'Dernière MAJ'

    def is_valid_badge(self, obj):
        if obj.is_valid:
            return format_html('<span style="color: #10b981;">✅ Valide</span>')
        return format_html('<span style="color: #ef4444;">❌ Invalide</span>')
    is_valid_badge.short_description = 'Validité'

    def is_stale_badge(self, obj):
        if obj.is_stale():
            return format_html('<span style="color: #f59e0b;">⚠️ Obsolète</span>')
        return format_html('<span style="color: #10b981;">✅ Récent</span>')
    is_stale_badge.short_description = 'Fraîcheur'

    actions = ['recalculate_selected_kpis']

    def recalculate_selected_kpis(self, request, queryset):
        """Action pour recalculer les KPI sélectionnés"""
        from .signals import force_kpi_recalculation

        result = force_kpi_recalculation(triggered_by=f"admin_{request.user.username}")

        if result['success']:
            self.message_user(
                request,
                f"✅ {result['message']} - {result['data']['success_count']} KPI recalculés"
            )
        else:
            self.message_user(
                request,
                f"❌ {result['message']}",
                level='ERROR'
            )

    recalculate_selected_kpis.short_description = "Recalculer les KPI sélectionnés"


@admin.register(KPICalculationLog)
class KPICalculationLogAdmin(admin.ModelAdmin):
    """
    Administration des logs de calcul KPI
    """
    list_display = [
        'created_at', 'calculation_type_display', 'triggered_by',
        'success_count', 'error_count', 'total_duration_display'
    ]
    list_filter = [
        'calculation_type', 'created_at', 'triggered_by'
    ]
    search_fields = ['triggered_by', 'kpis_updated']
    readonly_fields = [
        'calculation_type', 'kpis_updated', 'total_duration',
        'success_count', 'error_count', 'triggered_by', 'created_at'
    ]
    ordering = ['-created_at']

    def calculation_type_display(self, obj):
        colors = {
            'full': '#3b82f6',
            'partial': '#f59e0b',
            'triggered': '#10b981',
            'manual': '#8b5cf6'
        }
        color = colors.get(obj.calculation_type, '#6b7280')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.get_calculation_type_display()
        )
    calculation_type_display.short_description = 'Type'

    def total_duration_display(self, obj):
        if obj.total_duration < 1:
            return format_html(
                '<span style="color: #10b981;">{:.0f}ms</span>',
                obj.total_duration * 1000
            )
        elif obj.total_duration < 10:
            return format_html(
                '<span style="color: #f59e0b;">{:.2f}s</span>',
                obj.total_duration
            )
        else:
            return format_html(
                '<span style="color: #ef4444;">{:.2f}s</span>',
                obj.total_duration
            )
    total_duration_display.short_description = 'Durée'

    def has_add_permission(self, request):
        return False  # Pas de création manuelle

    def has_change_permission(self, request, obj=None):
        return False  # Pas de modification

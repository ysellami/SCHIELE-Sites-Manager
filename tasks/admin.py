from django.contrib import admin
from django.utils.html import format_html
from .models import TaskCategory, Task


@admin.register(TaskCategory)
class TaskCategoryAdmin(admin.ModelAdmin):
    list_display = ['nom', 'couleur_badge', 'ordre', 'created_at']
    list_editable = ['ordre']
    search_fields = ['nom', 'description']
    ordering = ['ordre', 'nom']

    def couleur_badge(self, obj):
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; border-radius: 12px;">{}</span>',
            obj.couleur,
            obj.nom
        )
    couleur_badge.short_description = 'Couleur'


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = [
        'titre', 'site', 'categorie', 'statut_badge', 'priorite_badge',
        'assignee', 'avancement_bar', 'date_echeance', 'is_en_retard_badge'
    ]
    list_filter = [
        'statut', 'priorite', 'categorie', 'site__region',
        'date_creation', 'date_echeance', 'assignee'
    ]
    search_fields = [
        'titre', 'description', 'site__code_site', 'site__libelle'
    ]
    readonly_fields = [
        'date_creation', 'updated_at', 'is_en_retard', 'jours_restants'
    ]

    fieldsets = (
        ('Identification', {
            'fields': ('titre', 'description', 'site', 'categorie')
        }),
        ('Statut et Priorité', {
            'fields': ('statut', 'priorite', 'assignee')
        }),
        ('Planning', {
            'fields': (
                'date_echeance', 'date_debut', 'date_fin',
                'is_en_retard', 'jours_restants'
            )
        }),
        ('Avancement', {
            'fields': ('avancement', 'temps_estime', 'temps_passe')
        }),
        ('Métadonnées', {
            'fields': ('date_creation', 'updated_at', 'created_by', 'updated_by', 'position'),
            'classes': ('collapse',)
        }),
    )

    def statut_badge(self, obj):
        color = obj.get_statut_color()
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; border-radius: 12px;">{}</span>',
            f'#{{"gray": "6b7280", "blue": "3b82f6", "yellow": "f59e0b", "green": "10b981", "red": "ef4444"}}[color]',
            obj.get_statut_display()
        )
    statut_badge.short_description = 'Statut'

    def priorite_badge(self, obj):
        color = obj.get_priorite_color()
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; border-radius: 12px;">{}</span>',
            f'#{{"green": "10b981", "blue": "3b82f6", "orange": "f97316", "red": "ef4444"}}[color]',
            obj.get_priorite_display()
        )
    priorite_badge.short_description = 'Priorité'

    def avancement_bar(self, obj):
        color = '#10b981' if obj.avancement >= 80 else '#f59e0b' if obj.avancement >= 50 else '#ef4444'
        return format_html(
            '<div style="width: 100px; background-color: #e5e7eb; border-radius: 10px; overflow: hidden;">'
            '<div style="width: {}%; background-color: {}; height: 20px; text-align: center; color: white; font-size: 12px; line-height: 20px;">'
            '{}%</div></div>',
            obj.avancement,
            color,
            obj.avancement
        )
    avancement_bar.short_description = 'Avancement'

    def is_en_retard_badge(self, obj):
        if obj.is_en_retard:
            return format_html('<span style="color: #ef4444; font-weight: bold;">⚠️ En retard</span>')
        return format_html('<span style="color: #10b981;">✅ À jour</span>')
    is_en_retard_badge.short_description = 'Planning'

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)

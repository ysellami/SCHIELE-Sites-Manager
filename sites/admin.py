from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import Site


@admin.register(Site)
class SiteAdmin(admin.ModelAdmin):
    list_display = [
        'code_station', 'libelle', 'type_de_traitement', 'capacite_en_lps',
        'region', 'statut_badge', 'avancement_bar', 'responsable_site',
        'criticite_badge', 'is_en_retard_badge'
    ]
    list_filter = [
        'type_de_traitement', 'statut', 'region', 'province',
        'criticite', 'situation_forage', 'created_at'
    ]
    search_fields = [
        'code_station', 'libelle', 'region', 'province',
        'chef_de_projet', 'responsable_travaux', 'commentaires'
    ]
    readonly_fields = [
        'created_at', 'updated_at', 'taux_avancement_display',
        'is_en_retard', 'has_coordinates', 'phases_terminees',
        'pourcentage_phases_terminees', 'duree_gc',
        'taux_facturation', 'taux_encaissement', 'ecart_budgetaire'
    ]

    fieldsets = (
        ('Identification de base', {
            'fields': ('region', 'code_station', 'province', 'libelle', 'type_de_traitement', 'capacite_en_lps')
        }),
        ('Dates importantes', {
            'fields': ('date_dos', 'date_dernier_forage'),
            'classes': ('collapse',)
        }),
        ('Études et validations', {
            'fields': ('essais_de_pompage', 'analyse_de_la_qualite_deau', 'validation_definitive_du_site_par_la_cls'),
            'classes': ('collapse',)
        }),
        ('Phases de travaux - Génie Civil', {
            'fields': ('gc_debut', 'gc_fin', 'duree_gc'),
            'classes': ('collapse',)
        }),
        ('Phases de travaux - Raccordements', {
            'fields': (
                'raccordement_eb_debut', 'raccordement_eb_fin',
                'hydraulique_interne_debut', 'hydraulique_interne_fin',
                'raccordement_et_debut', 'raccordement_et_fin',
                'rejet_debut', 'rejet_fin'
            ),
            'classes': ('collapse',)
        }),
        ('Phases de travaux - Électricité', {
            'fields': (
                'reception_devis_raccord_elec', 'raccord_elec_debut',
                'raccord_elec_fin', 'raccord_elec_pose_compteur'
            ),
            'classes': ('collapse',)
        }),
        ('Mise en service', {
            'fields': ('mise_en_service_debut', 'mise_en_service_fin', 'mise_en_eau'),
            'classes': ('collapse',)
        }),
        ('Informations complémentaires', {
            'fields': ('situation_forage', 'commentaires', 'reception_provisoire'),
            'classes': ('collapse',)
        }),
        ('Responsables', {
            'fields': ('chef_de_projet', 'responsable_travaux', 'responsable_site', 'chef_projet'),
            'classes': ('collapse',)
        }),
        ('Acteurs du projet', {
            'fields': ('maitre_oeuvre', 'entreprise_principale'),
            'classes': ('collapse',)
        }),
        ('Données financières', {
            'fields': (
                'budget_previsionnel', 'montant_facture', 'montant_paye',
                'taux_facturation', 'taux_encaissement', 'ecart_budgetaire'
            ),
            'classes': ('collapse',)
        }),
        ('Dates contractuelles', {
            'fields': ('date_debut_contractuelle', 'date_fin_contractuelle', 'date_debut_effective', 'date_fin_effective'),
            'classes': ('collapse',)
        }),
        ('Planning contractuel', {
            'fields': ('pv_prevue', 'date_de_fin_contractuelle', 'date_de_fin_prevue')
        }),
        ('Délais et risques', {
            'fields': ('delai_globale', 'depassement', 'risque_de_penalite', 'criticite')
        }),
        ('Géolocalisation', {
            'fields': ('latitude', 'longitude', 'has_coordinates'),
            'classes': ('collapse',)
        }),
        ('Statut et avancement', {
            'fields': ('statut', 'avancement', 'taux_avancement_display', 'phases_terminees', 'pourcentage_phases_terminees', 'is_en_retard')
        }),
        ('Métadonnées', {
            'fields': ('created_at', 'updated_at', 'created_by', 'updated_by'),
            'classes': ('collapse',)
        }),
    )

    def statut_badge(self, obj):
        colors = {
            'non_lance': '#6b7280',
            'en_preparation': '#f59e0b',
            'en_execution': '#3b82f6',
            'mise_en_service': '#8b5cf6',
            'mise_en_eau': '#06b6d4',
            'livre': '#10b981',
            'receptionne': '#059669',
            'bloque': '#ef4444'
        }
        color = colors.get(obj.statut, '#6b7280')
        return format_html(
            '<span class="badge" style="background-color: {}; color: white; padding: 3px 8px; border-radius: 12px;">{}</span>',
            color,
            obj.get_statut_display()
        )
    statut_badge.short_description = 'Statut'

    def avancement_bar(self, obj):
        color = 'success' if obj.avancement >= 80 else 'warning' if obj.avancement >= 50 else 'danger'
        return format_html(
            '<div style="width: 100px; background-color: #e5e7eb; border-radius: 10px; overflow: hidden;">'
            '<div style="width: {}%; background-color: {}; height: 20px; text-align: center; color: white; font-size: 12px; line-height: 20px;">'
            '{}%</div></div>',
            obj.avancement,
            '#10b981' if color == 'success' else '#f59e0b' if color == 'warning' else '#ef4444',
            obj.avancement
        )
    avancement_bar.short_description = 'Avancement'

    def is_en_retard_badge(self, obj):
        if obj.is_en_retard:
            return format_html(
                '<span style="color: #ef4444; font-weight: bold;">⚠️ En retard</span>'
            )
        return format_html('<span style="color: #10b981;">✅ À jour</span>')
    is_en_retard_badge.short_description = 'Planning'

    def criticite_badge(self, obj):
        colors = {
            'faible': '#10b981',
            'moyenne': '#f59e0b',
            'elevee': '#f97316',
            'critique': '#ef4444'
        }
        color = colors.get(obj.criticite, '#6b7280')
        return format_html(
            '<span class="badge" style="background-color: {}; color: white; padding: 3px 8px; border-radius: 12px;">{}</span>',
            color,
            obj.get_criticite_display()
        )
    criticite_badge.short_description = 'Criticité'

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)

"""
Système de calcul automatique des KPI pour le dashboard
"""

import time
import logging
from decimal import Decimal
from typing import Dict, List, Optional, Any
from django.db import transaction
from django.db.models import Count, Sum, Avg, Q, F
from django.utils import timezone
from django.core.cache import cache

from .models import DashboardKPI, KPICalculationLog
from sites.models import Site

logger = logging.getLogger(__name__)


class KPICalculator:
    """
    Classe principale pour le calcul des KPI du dashboard
    """
    
    def __init__(self):
        self.calculation_start_time = None
        self.errors = []
        self.success_count = 0
        self.updated_kpis = []
    
    def calculate_all_kpis(self, triggered_by: str = "system") -> Dict[str, Any]:
        """
        Calcule tous les KPI et les stocke en base
        """
        logger.info("🔄 Début du calcul complet des KPI")
        self.calculation_start_time = time.time()
        self.errors = []
        self.success_count = 0
        self.updated_kpis = []
        
        try:
            with transaction.atomic():
                # 1. KPI Sites
                self._calculate_sites_kpis()
                
                # 2. KPI Pourcentages
                self._calculate_percentage_kpis()
                
                # 3. KPI Financiers
                self._calculate_financial_kpis()
                
                # 4. KPI Tâches
                self._calculate_tasks_kpis()
                
                # 5. KPI Statuts Spécifiques
                self._calculate_status_kpis()
                
                # Log du calcul
                self._log_calculation(
                    calculation_type=KPICalculationLog.CalculationType.FULL_RECALCULATION,
                    triggered_by=triggered_by
                )
                
        except Exception as e:
            logger.error(f"❌ Erreur lors du calcul des KPI: {e}")
            self.errors.append(str(e))
        
        duration = time.time() - self.calculation_start_time
        logger.info(f"✅ Calcul des KPI terminé en {duration:.2f}s - {self.success_count} succès, {len(self.errors)} erreurs")
        
        return {
            'success': len(self.errors) == 0,
            'duration': duration,
            'success_count': self.success_count,
            'error_count': len(self.errors),
            'errors': self.errors,
            'updated_kpis': self.updated_kpis
        }
    
    def _calculate_sites_kpis(self):
        """Calcule les KPI liés aux sites"""
        logger.debug("📊 Calcul des KPI Sites")
        
        # Total des sites
        total_sites = Site.objects.count()
        self._save_kpi(DashboardKPI.KPIType.TOTAL_SITES, value_int=total_sites)
        
        # Sites par statut
        statut_counts = Site.objects.values('statut').annotate(count=Count('id'))
        statut_dict = {item['statut']: item['count'] for item in statut_counts}
        
        # Sites livrés
        sites_livres = statut_dict.get(Site.Statut.LIVRE, 0)
        self._save_kpi(DashboardKPI.KPIType.SITES_LIVRES, value_int=sites_livres)
        
        # Sites mise en service
        sites_mise_en_service = statut_dict.get(Site.Statut.MISE_EN_SERVICE, 0)
        self._save_kpi(DashboardKPI.KPIType.SITES_MISE_EN_SERVICE, value_int=sites_mise_en_service)
        
        # Sites mise en eau
        sites_mise_en_eau = statut_dict.get(Site.Statut.MISE_EN_EAU, 0)
        self._save_kpi(DashboardKPI.KPIType.SITES_MISE_EN_EAU, value_int=sites_mise_en_eau)
        
        # Sites réceptionnés
        sites_receptionnes = statut_dict.get(Site.Statut.RECEPTIONNE, 0)
        self._save_kpi(DashboardKPI.KPIType.SITES_RECEPTIONNES, value_int=sites_receptionnes)
        
        # Sites bloqués
        sites_bloques = statut_dict.get(Site.Statut.BLOQUE, 0)
        self._save_kpi(DashboardKPI.KPIType.SITES_BLOQUES, value_int=sites_bloques)
        
        # Sites en cours (en exécution + mise en service + mise en eau)
        sites_en_cours = (
            statut_dict.get(Site.Statut.EN_EXECUTION, 0) +
            statut_dict.get(Site.Statut.MISE_EN_SERVICE, 0) +
            statut_dict.get(Site.Statut.MISE_EN_EAU, 0)
        )
        self._save_kpi(DashboardKPI.KPIType.SITES_EN_COURS, value_int=sites_en_cours)
        
        # Sites opérationnels (livrés + réceptionnés)
        sites_operationnels = sites_livres + sites_receptionnes
        self._save_kpi(DashboardKPI.KPIType.SITES_OPERATIONNELS, value_int=sites_operationnels)
        
        # Sites en retard
        sites_en_retard = Site.objects.filter(
            date_de_fin_contractuelle__lt=timezone.now().date()
        ).exclude(
            statut__in=[Site.Statut.LIVRE, Site.Statut.RECEPTIONNE]
        ).count()
        self._save_kpi(DashboardKPI.KPIType.SITES_EN_RETARD, value_int=sites_en_retard)
        
        # Sites manquant de ressources en eau (exemple de logique)
        sites_manque_eau = Site.objects.filter(
            situation_forage__in=[Site.SituationForage.NON_REALISE, Site.SituationForage.EN_COURS]
        ).count()
        self._save_kpi(DashboardKPI.KPIType.SITES_MANQUE_EAU, value_int=sites_manque_eau)

        # === NOUVEAUX KPI BASÉS SUR LES CHAMPS AJOUTÉS ===

        # Sites avec risque de pénalité
        sites_risque_penalite = Site.objects.filter(risque_de_penalite=True).count()
        self._save_kpi(DashboardKPI.KPIType.SITES_RISQUE_PENALITE, value_int=sites_risque_penalite)

        # Sites par criticité
        criticite_counts = Site.objects.values('criticite').annotate(count=Count('id'))
        criticite_dict = {item['criticite']: item['count'] for item in criticite_counts}

        sites_criticite_elevee = criticite_dict.get(Site.Criticite.ELEVEE, 0) + criticite_dict.get(Site.Criticite.CRITIQUE, 0)
        self._save_kpi(DashboardKPI.KPIType.SITES_CRITICITE_ELEVEE, value_int=sites_criticite_elevee)

        # Sites avec coordonnées GPS
        sites_avec_gps = Site.objects.filter(
            latitude__isnull=False,
            longitude__isnull=False
        ).count()
        self._save_kpi(DashboardKPI.KPIType.SITES_AVEC_GPS, value_int=sites_avec_gps)

        # Capacité totale installée
        capacite_totale = Site.objects.aggregate(
            total=Sum('capacite_en_lps')
        )['total'] or Decimal('0.00')
        self._save_kpi(DashboardKPI.KPIType.CAPACITE_TOTALE_LPS, value_decimal=capacite_totale)

        # Sites avec essais de pompage terminés
        sites_essais_pompage = Site.objects.filter(essais_de_pompage=True).count()
        self._save_kpi(DashboardKPI.KPIType.SITES_ESSAIS_POMPAGE, value_int=sites_essais_pompage)

        # Sites avec analyse qualité eau terminée
        sites_analyse_eau = Site.objects.filter(analyse_de_la_qualite_deau=True).count()
        self._save_kpi(DashboardKPI.KPIType.SITES_ANALYSE_EAU, value_int=sites_analyse_eau)

        # Sites validés par CLS
        sites_valides_cls = Site.objects.filter(validation_definitive_du_site_par_la_cls=True).count()
        self._save_kpi(DashboardKPI.KPIType.SITES_VALIDES_CLS, value_int=sites_valides_cls)

        logger.debug(f"✅ KPI Sites calculés: {total_sites} sites total")
    
    def _calculate_percentage_kpis(self):
        """Calcule les KPI en pourcentage"""
        logger.debug("📊 Calcul des KPI Pourcentages")
        
        total_sites = DashboardKPI.get_kpi_value(DashboardKPI.KPIType.TOTAL_SITES, 0)
        
        if total_sites > 0:
            # Pourcentage en cours
            sites_en_cours = DashboardKPI.get_kpi_value(DashboardKPI.KPIType.SITES_EN_COURS, 0)
            pourcentage_en_cours = (sites_en_cours / total_sites) * 100
            self._save_kpi(DashboardKPI.KPIType.POURCENTAGE_EN_COURS, value_percentage=pourcentage_en_cours)
            
            # Pourcentage en retard
            sites_en_retard = DashboardKPI.get_kpi_value(DashboardKPI.KPIType.SITES_EN_RETARD, 0)
            pourcentage_en_retard = (sites_en_retard / total_sites) * 100
            self._save_kpi(DashboardKPI.KPIType.POURCENTAGE_EN_RETARD, value_percentage=pourcentage_en_retard)
            
            # Pourcentage opérationnels
            sites_operationnels = DashboardKPI.get_kpi_value(DashboardKPI.KPIType.SITES_OPERATIONNELS, 0)
            pourcentage_operationnels = (sites_operationnels / total_sites) * 100
            self._save_kpi(DashboardKPI.KPIType.POURCENTAGE_OPERATIONNELS, value_percentage=pourcentage_operationnels)
            
            # Avancement moyen
            avancement_moyen = Site.objects.aggregate(
                avg_avancement=Avg('avancement')
            )['avg_avancement'] or 0
            self._save_kpi(DashboardKPI.KPIType.AVANCEMENT_MOYEN, value_percentage=float(avancement_moyen))
        else:
            # Tous les pourcentages à zéro si pas de sites
            self._save_kpi(DashboardKPI.KPIType.POURCENTAGE_EN_COURS, value_percentage=0.0)
            self._save_kpi(DashboardKPI.KPIType.POURCENTAGE_EN_RETARD, value_percentage=0.0)
            self._save_kpi(DashboardKPI.KPIType.POURCENTAGE_OPERATIONNELS, value_percentage=0.0)
            self._save_kpi(DashboardKPI.KPIType.AVANCEMENT_MOYEN, value_percentage=0.0)
        
        logger.debug("✅ KPI Pourcentages calculés")
    
    def _calculate_financial_kpis(self):
        """Calcule les KPI financiers"""
        logger.debug("📊 Calcul des KPI Financiers")

        try:
            # Budget total prévisionnel
            budget_total = Site.objects.aggregate(
                total=Sum('budget_previsionnel')
            )['total'] or Decimal('0.00')
            self._save_kpi(DashboardKPI.KPIType.BUDGET_TOTAL, value_decimal=budget_total)

            # Montant total facturé (utilise le nouveau champ montant_facture)
            montant_facture_total = Site.objects.aggregate(
                total=Sum('montant_facture')
            )['total'] or Decimal('0.00')
            self._save_kpi(DashboardKPI.KPIType.MONTANT_FACTURE_TOTAL, value_decimal=montant_facture_total)

            # Montant total payé (utilise le nouveau champ montant_paye)
            montant_paye_total = Site.objects.aggregate(
                total=Sum('montant_paye')
            )['total'] or Decimal('0.00')
            self._save_kpi(DashboardKPI.KPIType.MONTANT_PAYE_TOTAL, value_decimal=montant_paye_total)

            # Taux de facturation (facturé / budget prévisionnel)
            if budget_total > 0:
                taux_facturation = float((montant_facture_total / budget_total) * 100)
                self._save_kpi(DashboardKPI.KPIType.TAUX_FACTURATION, value_percentage=taux_facturation)
            else:
                self._save_kpi(DashboardKPI.KPIType.TAUX_FACTURATION, value_percentage=0.0)

            # Taux d'encaissement (payé / facturé)
            if montant_facture_total > 0:
                taux_encaissement = float((montant_paye_total / montant_facture_total) * 100)
                self._save_kpi(DashboardKPI.KPIType.TAUX_ENCAISSEMENT, value_percentage=taux_encaissement)
            else:
                self._save_kpi(DashboardKPI.KPIType.TAUX_ENCAISSEMENT, value_percentage=0.0)

            # Prix de vente prévu total
            pv_prevue_total = Site.objects.aggregate(
                total=Sum('pv_prevue')
            )['total'] or Decimal('0.00')
            self._save_kpi(DashboardKPI.KPIType.PV_PREVUE_TOTAL, value_decimal=pv_prevue_total)

            # Marge prévue (PV prévu - Budget prévisionnel)
            if budget_total > 0 and pv_prevue_total > 0:
                marge_prevue = pv_prevue_total - budget_total
                taux_marge_prevue = float((marge_prevue / pv_prevue_total) * 100)
                self._save_kpi(DashboardKPI.KPIType.MARGE_PREVUE_TOTAL, value_decimal=marge_prevue)
                self._save_kpi(DashboardKPI.KPIType.TAUX_MARGE_PREVUE, value_percentage=taux_marge_prevue)
            else:
                self._save_kpi(DashboardKPI.KPIType.MARGE_PREVUE_TOTAL, value_decimal=Decimal('0.00'))
                self._save_kpi(DashboardKPI.KPIType.TAUX_MARGE_PREVUE, value_percentage=0.0)

        except Exception as e:
            logger.warning(f"⚠️ Erreur calcul KPI financiers: {e}")
            self.errors.append(f"KPI Financiers: {e}")

        logger.debug("✅ KPI Financiers calculés")
    
    def _calculate_tasks_kpis(self):
        """Calcule les KPI des tâches"""
        logger.debug("📊 Calcul des KPI Tâches")
        
        try:
            # Pour l'instant, valeurs par défaut (nécessite le modèle Task)
            self._save_kpi(DashboardKPI.KPIType.TOTAL_TACHES, value_int=0)
            self._save_kpi(DashboardKPI.KPIType.TACHES_TERMINEES, value_int=0)
            self._save_kpi(DashboardKPI.KPIType.TACHES_EN_COURS, value_int=0)
            self._save_kpi(DashboardKPI.KPIType.TACHES_EN_RETARD, value_int=0)
            self._save_kpi(DashboardKPI.KPIType.TACHES_A_FAIRE, value_int=0)
            
        except Exception as e:
            logger.warning(f"⚠️ Erreur calcul KPI tâches: {e}")
            self.errors.append(f"KPI Tâches: {e}")
        
        logger.debug("✅ KPI Tâches calculés")
    
    def _calculate_status_kpis(self):
        """Calcule les KPI de statuts spécifiques"""
        logger.debug("📊 Calcul des KPI Statuts")
        
        # Ces KPI sont des alias pour faciliter l'accès
        sites_livres = DashboardKPI.get_kpi_value(DashboardKPI.KPIType.SITES_LIVRES, 0)
        sites_mise_en_service = DashboardKPI.get_kpi_value(DashboardKPI.KPIType.SITES_MISE_EN_SERVICE, 0)
        sites_mise_en_eau = DashboardKPI.get_kpi_value(DashboardKPI.KPIType.SITES_MISE_EN_EAU, 0)
        sites_receptionnes = DashboardKPI.get_kpi_value(DashboardKPI.KPIType.SITES_RECEPTIONNES, 0)
        
        self._save_kpi(DashboardKPI.KPIType.STATUT_LIVRAISON, value_int=sites_livres)
        self._save_kpi(DashboardKPI.KPIType.STATUT_MISE_EN_SERVICE, value_int=sites_mise_en_service)
        self._save_kpi(DashboardKPI.KPIType.STATUT_MISE_EN_EAU, value_int=sites_mise_en_eau)
        self._save_kpi(DashboardKPI.KPIType.STATUT_RECEPTION, value_int=sites_receptionnes)
        
        logger.debug("✅ KPI Statuts calculés")
    
    def _save_kpi(self, kpi_type: str, value_int: int = None, 
                  value_decimal: Decimal = None, value_percentage: float = None):
        """Sauvegarde un KPI en base"""
        try:
            kpi, created = DashboardKPI.objects.get_or_create(
                kpi_type=kpi_type,
                defaults={
                    'value_int': value_int,
                    'value_decimal': value_decimal,
                    'value_percentage': value_percentage,
                    'is_valid': True,
                    'error_message': ''
                }
            )
            
            if not created:
                kpi.value_int = value_int
                kpi.value_decimal = value_decimal
                kpi.value_percentage = value_percentage
                kpi.is_valid = True
                kpi.error_message = ''
                kpi.last_calculated = timezone.now()
                kpi.save()
            
            self.success_count += 1
            self.updated_kpis.append(kpi_type)
            
            # Cache pour accès rapide
            cache_key = f"kpi_{kpi_type}"
            cache.set(cache_key, kpi.get_value(), timeout=3600)  # 1 heure
            
        except Exception as e:
            logger.error(f"❌ Erreur sauvegarde KPI {kpi_type}: {e}")
            self.errors.append(f"{kpi_type}: {e}")
    
    def _log_calculation(self, calculation_type: str, triggered_by: str):
        """Enregistre le log du calcul"""
        try:
            duration = time.time() - self.calculation_start_time
            
            KPICalculationLog.objects.create(
                calculation_type=calculation_type,
                kpis_updated=self.updated_kpis,
                total_duration=duration,
                success_count=self.success_count,
                error_count=len(self.errors),
                triggered_by=triggered_by
            )
            
        except Exception as e:
            logger.error(f"❌ Erreur log calcul KPI: {e}")
    
    def calculate_specific_kpis(self, kpi_types: List[str], triggered_by: str = "partial") -> Dict[str, Any]:
        """Calcule seulement des KPI spécifiques"""
        logger.info(f"🔄 Calcul partiel des KPI: {kpi_types}")
        
        self.calculation_start_time = time.time()
        self.errors = []
        self.success_count = 0
        self.updated_kpis = []
        
        # Logique de calcul partiel selon les KPI demandés
        # À implémenter selon les besoins
        
        duration = time.time() - self.calculation_start_time
        
        self._log_calculation(
            calculation_type=KPICalculationLog.CalculationType.PARTIAL_UPDATE,
            triggered_by=triggered_by
        )
        
        return {
            'success': len(self.errors) == 0,
            'duration': duration,
            'success_count': self.success_count,
            'error_count': len(self.errors),
            'errors': self.errors,
            'updated_kpis': self.updated_kpis
        }

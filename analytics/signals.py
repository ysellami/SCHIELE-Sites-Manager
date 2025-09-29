"""
Signaux Django pour le déclenchement automatique des calculs KPI
"""

import logging
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.core.cache import cache
from django.utils import timezone

from sites.models import Site
from .kpi_calculator import KPICalculator
from .models import DashboardKPI

logger = logging.getLogger(__name__)


class KPISignalHandler:
    """
    Gestionnaire des signaux pour les KPI
    Évite les recalculs trop fréquents avec un système de debouncing
    """
    
    def __init__(self):
        self.last_calculation = None
        self.min_interval_seconds = 30  # Minimum 30 secondes entre les recalculs
        self.pending_calculation = False
    
    def should_recalculate(self) -> bool:
        """Détermine si un recalcul est nécessaire"""
        now = timezone.now()
        
        if self.last_calculation is None:
            return True
        
        time_since_last = (now - self.last_calculation).total_seconds()
        return time_since_last >= self.min_interval_seconds
    
    def schedule_calculation(self, triggered_by: str = "signal"):
        """Programme un calcul des KPI"""
        if not self.should_recalculate():
            logger.debug(f"⏳ Calcul KPI ignoré (trop récent) - déclenché par: {triggered_by}")
            return
        
        if self.pending_calculation:
            logger.debug(f"⏳ Calcul KPI déjà en cours - déclenché par: {triggered_by}")
            return
        
        try:
            self.pending_calculation = True
            logger.info(f"🔄 Déclenchement calcul KPI - par: {triggered_by}")
            
            calculator = KPICalculator()
            result = calculator.calculate_all_kpis(triggered_by=triggered_by)
            
            if result['success']:
                logger.info(f"✅ Calcul KPI réussi en {result['duration']:.2f}s")
                self.last_calculation = timezone.now()
                
                # Invalider le cache du dashboard
                cache.delete('dashboard_kpis')
                
            else:
                logger.error(f"❌ Calcul KPI échoué: {result['errors']}")
                
        except Exception as e:
            logger.error(f"❌ Erreur lors du calcul KPI: {e}")
        finally:
            self.pending_calculation = False


# Instance globale du gestionnaire
kpi_handler = KPISignalHandler()


@receiver(post_save, sender=Site)
def site_saved_handler(sender, instance, created, **kwargs):
    """
    Déclenché après la sauvegarde d'un site
    """
    action = "créé" if created else "modifié"
    logger.debug(f"📡 Signal: Site {instance.code_station} {action}")
    
    # Déclencher le recalcul des KPI
    kpi_handler.schedule_calculation(f"site_{action}_{instance.code_station}")


@receiver(post_delete, sender=Site)
def site_deleted_handler(sender, instance, **kwargs):
    """
    Déclenché après la suppression d'un site
    """
    logger.debug(f"📡 Signal: Site {instance.code_station} supprimé")
    
    # Déclencher le recalcul des KPI
    kpi_handler.schedule_calculation(f"site_supprimé_{instance.code_station}")


# Signaux pour d'autres modèles (à ajouter selon les besoins)

# @receiver(post_save, sender=Task)
# def task_saved_handler(sender, instance, created, **kwargs):
#     """Déclenché après la sauvegarde d'une tâche"""
#     action = "créée" if created else "modifiée"
#     logger.debug(f"📡 Signal: Tâche {instance.id} {action}")
#     kpi_handler.schedule_calculation(f"task_{action}_{instance.id}")

# @receiver(post_delete, sender=Task)
# def task_deleted_handler(sender, instance, **kwargs):
#     """Déclenché après la suppression d'une tâche"""
#     logger.debug(f"📡 Signal: Tâche {instance.id} supprimée")
#     kpi_handler.schedule_calculation(f"task_supprimée_{instance.id}")

# @receiver(post_save, sender=Facture)
# def facture_saved_handler(sender, instance, created, **kwargs):
#     """Déclenché après la sauvegarde d'une facture"""
#     action = "créée" if created else "modifiée"
#     logger.debug(f"📡 Signal: Facture {instance.id} {action}")
#     kpi_handler.schedule_calculation(f"facture_{action}_{instance.id}")


def force_kpi_recalculation(triggered_by: str = "manual"):
    """
    Force un recalcul immédiat des KPI (bypass du debouncing)
    """
    logger.info(f"🔄 Forçage du recalcul KPI - par: {triggered_by}")
    
    try:
        calculator = KPICalculator()
        result = calculator.calculate_all_kpis(triggered_by=triggered_by)
        
        if result['success']:
            logger.info(f"✅ Recalcul forcé réussi en {result['duration']:.2f}s")
            kpi_handler.last_calculation = timezone.now()
            
            # Invalider le cache
            cache.delete('dashboard_kpis')
            
            return {
                'success': True,
                'message': f"KPI recalculés avec succès en {result['duration']:.2f}s",
                'data': result
            }
        else:
            logger.error(f"❌ Recalcul forcé échoué: {result['errors']}")
            return {
                'success': False,
                'message': f"Erreur lors du recalcul: {', '.join(result['errors'])}",
                'data': result
            }
            
    except Exception as e:
        logger.error(f"❌ Erreur lors du recalcul forcé: {e}")
        return {
            'success': False,
            'message': f"Erreur système: {str(e)}",
            'data': None
        }


def get_kpi_status():
    """
    Retourne le statut des KPI (dernière mise à jour, validité, etc.)
    """
    try:
        # Récupérer tous les KPI
        kpis = DashboardKPI.objects.all().order_by('kpi_type')
        
        if not kpis.exists():
            return {
                'status': 'empty',
                'message': 'Aucun KPI calculé',
                'last_update': None,
                'total_kpis': 0,
                'valid_kpis': 0,
                'stale_kpis': 0
            }
        
        # Statistiques
        total_kpis = kpis.count()
        valid_kpis = kpis.filter(is_valid=True).count()
        
        # KPI obsolètes (plus de 1 heure)
        stale_kpis = sum(1 for kpi in kpis if kpi.is_stale(max_age_minutes=60))
        
        # Dernière mise à jour
        last_update = kpis.filter(is_valid=True).order_by('-last_calculated').first()
        last_update_time = last_update.last_calculated if last_update else None
        
        # Déterminer le statut global
        if valid_kpis == 0:
            status = 'invalid'
            message = 'Tous les KPI sont invalides'
        elif stale_kpis > total_kpis * 0.5:  # Plus de 50% obsolètes
            status = 'stale'
            message = f'{stale_kpis} KPI obsolètes sur {total_kpis}'
        elif valid_kpis == total_kpis:
            status = 'healthy'
            message = 'Tous les KPI sont à jour'
        else:
            status = 'partial'
            message = f'{valid_kpis} KPI valides sur {total_kpis}'
        
        return {
            'status': status,
            'message': message,
            'last_update': last_update_time,
            'total_kpis': total_kpis,
            'valid_kpis': valid_kpis,
            'stale_kpis': stale_kpis,
            'kpis': [
                {
                    'type': kpi.kpi_type,
                    'display_name': kpi.get_kpi_type_display(),
                    'value': kpi.get_display_value(),
                    'last_calculated': kpi.last_calculated,
                    'is_valid': kpi.is_valid,
                    'is_stale': kpi.is_stale(),
                    'error_message': kpi.error_message
                }
                for kpi in kpis
            ]
        }
        
    except Exception as e:
        logger.error(f"❌ Erreur lors de la récupération du statut KPI: {e}")
        return {
            'status': 'error',
            'message': f'Erreur: {str(e)}',
            'last_update': None,
            'total_kpis': 0,
            'valid_kpis': 0,
            'stale_kpis': 0
        }

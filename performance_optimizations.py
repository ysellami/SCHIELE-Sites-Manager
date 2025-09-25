"""
Optimisations de performance pour SCHIELE SITE MANAGER
Configuration et utilitaires pour améliorer les performances Django
"""

from django.db import models
from django.core.cache import cache
from django.utils import timezone
from functools import wraps
import logging

logger = logging.getLogger(__name__)


def cache_result(timeout=300, key_prefix=''):
    """
    Décorateur pour mettre en cache les résultats de fonctions
    
    Args:
        timeout (int): Durée du cache en secondes (défaut: 5 minutes)
        key_prefix (str): Préfixe pour la clé de cache
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Générer une clé de cache unique
            cache_key = f"{key_prefix}_{func.__name__}_{hash(str(args) + str(kwargs))}"
            
            # Essayer de récupérer depuis le cache
            result = cache.get(cache_key)
            if result is not None:
                logger.debug(f"Cache hit pour {func.__name__}")
                return result
            
            # Calculer et mettre en cache
            result = func(*args, **kwargs)
            cache.set(cache_key, result, timeout)
            logger.debug(f"Cache miss pour {func.__name__}, résultat mis en cache")
            
            return result
        return wrapper
    return decorator


class OptimizedQuerySetMixin:
    """
    Mixin pour optimiser les QuerySets Django
    """
    
    @classmethod
    def get_optimized_queryset(cls):
        """
        Retourne un QuerySet optimisé avec select_related et prefetch_related
        """
        queryset = cls.objects.all()
        
        # Ajouter select_related pour les ForeignKey
        foreign_keys = [
            field.name for field in cls._meta.get_fields()
            if isinstance(field, models.ForeignKey)
        ]
        if foreign_keys:
            queryset = queryset.select_related(*foreign_keys)
        
        # Ajouter prefetch_related pour les ManyToMany et reverse ForeignKey
        many_to_many = [
            field.name for field in cls._meta.get_fields()
            if isinstance(field, (models.ManyToManyField, models.ForeignKey))
            and hasattr(field, 'related_name')
        ]
        if many_to_many:
            queryset = queryset.prefetch_related(*many_to_many)
        
        return queryset


class DatabaseOptimizations:
    """
    Classe utilitaire pour les optimisations de base de données
    """
    
    @staticmethod
    def bulk_create_or_update(model_class, objects, batch_size=1000):
        """
        Création ou mise à jour en lot pour de meilleures performances
        
        Args:
            model_class: Classe du modèle Django
            objects: Liste d'objets à créer/mettre à jour
            batch_size: Taille des lots (défaut: 1000)
        """
        created_count = 0
        updated_count = 0
        
        for i in range(0, len(objects), batch_size):
            batch = objects[i:i + batch_size]
            
            try:
                # Essayer la création en lot
                model_class.objects.bulk_create(batch, ignore_conflicts=True)
                created_count += len(batch)
                
            except Exception as e:
                logger.warning(f"Bulk create échoué, tentative de mise à jour: {e}")
                
                # Si la création échoue, essayer la mise à jour
                for obj in batch:
                    try:
                        obj.save()
                        updated_count += 1
                    except Exception as update_error:
                        logger.error(f"Erreur mise à jour objet {obj}: {update_error}")
        
        logger.info(f"Bulk operation terminée: {created_count} créés, {updated_count} mis à jour")
        return created_count, updated_count
    
    @staticmethod
    def optimize_queryset_for_list_view(queryset, select_related_fields=None, prefetch_related_fields=None):
        """
        Optimise un QuerySet pour les vues de liste
        
        Args:
            queryset: QuerySet à optimiser
            select_related_fields: Liste des champs pour select_related
            prefetch_related_fields: Liste des champs pour prefetch_related
        """
        if select_related_fields:
            queryset = queryset.select_related(*select_related_fields)
        
        if prefetch_related_fields:
            queryset = queryset.prefetch_related(*prefetch_related_fields)
        
        # Utiliser only() pour limiter les champs récupérés si nécessaire
        # queryset = queryset.only('field1', 'field2', ...)
        
        return queryset


class CacheKeys:
    """
    Constantes pour les clés de cache
    """
    SITE_STATS = 'site_stats'
    DASHBOARD_DATA = 'dashboard_data'
    USER_PERMISSIONS = 'user_permissions_{user_id}'
    SITE_LIST = 'site_list_{filters_hash}'
    TASK_STATS = 'task_stats'
    FINANCIAL_STATS = 'financial_stats'
    
    @classmethod
    def get_user_permissions_key(cls, user_id):
        return cls.USER_PERMISSIONS.format(user_id=user_id)
    
    @classmethod
    def get_site_list_key(cls, filters_hash):
        return cls.SITE_LIST.format(filters_hash=filters_hash)


class PerformanceMiddleware:
    """
    Middleware pour surveiller les performances
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        import time
        
        start_time = time.time()
        response = self.get_response(request)
        end_time = time.time()
        
        # Log des requêtes lentes
        duration = end_time - start_time
        if duration > 1.0:  # Plus d'1 seconde
            logger.warning(
                f"Requête lente détectée: {request.path} - {duration:.2f}s"
            )
        
        # Ajouter l'en-tête de temps de réponse
        response['X-Response-Time'] = f"{duration:.3f}s"
        
        return response


# Utilitaires pour les requêtes optimisées
def get_sites_with_stats():
    """
    Récupère les sites avec leurs statistiques en une seule requête
    """
    from sites.models import Site
    
    return Site.objects.select_related(
        'responsable_site', 'chef_projet'
    ).prefetch_related(
        'tasks', 'documents'
    ).annotate(
        nb_tasks=models.Count('tasks'),
        nb_documents=models.Count('documents'),
        tasks_completed=models.Count('tasks', filter=models.Q(tasks__statut='termine'))
    )


def get_dashboard_stats():
    """
    Récupère toutes les statistiques du dashboard en une seule requête optimisée
    """
    from sites.models import Site
    from tasks.models import Task
    from django.db.models import Count, Sum, Avg, Q
    
    today = timezone.now().date()
    
    # Statistiques des sites
    site_stats = Site.objects.aggregate(
        total_sites=Count('id'),
        sites_operationnels=Count('id', filter=Q(statut__in=['livre', 'receptionne'])),
        sites_en_cours=Count('id', filter=Q(statut__in=['en_execution', 'mise_en_service'])),
        sites_en_retard=Count('id', filter=Q(
            date_de_fin_contractuelle__lt=today,
            statut__in=['en_preparation', 'en_execution']
        )),
        avg_avancement=Avg('avancement'),
        total_budget=Sum('budget_previsionnel'),
        total_facture=Sum('montant_facture'),
        total_paye=Sum('montant_paye')
    )
    
    # Statistiques des tâches
    task_stats = Task.objects.aggregate(
        total_tasks=Count('id'),
        tasks_completed=Count('id', filter=Q(statut='termine')),
        tasks_in_progress=Count('id', filter=Q(statut='en_cours')),
        tasks_overdue=Count('id', filter=Q(
            date_fin__lt=today,
            statut__in=['en_attente', 'en_cours']
        ))
    )
    
    return {
        'sites': site_stats,
        'tasks': task_stats,
        'generated_at': timezone.now()
    }


# Configuration des index de base de données recommandés
DATABASE_INDEXES = {
    'sites_site': [
        ['statut', 'region'],
        ['type_de_traitement', 'statut'],
        ['date_de_fin_contractuelle', 'statut'],
        ['responsable_site', 'statut'],
        ['updated_at'],
        ['created_at']
    ],
    'tasks_task': [
        ['site', 'statut'],
        ['date_fin', 'statut'],
        ['responsable', 'statut'],
        ['priorite', 'statut']
    ],
    'docs_document': [
        ['site', 'is_active'],
        ['categorie', 'is_active'],
        ['date_creation'],
        ['date_modification']
    ]
}


# Configuration de cache recommandée
CACHE_SETTINGS = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': 'redis://127.0.0.1:6379/1',
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
        },
        'KEY_PREFIX': 'schiele_site_manager',
        'TIMEOUT': 300,  # 5 minutes par défaut
    }
}


# Configuration de logging pour les performances
PERFORMANCE_LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'performance_file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': 'logs/performance.log',
            'formatter': 'verbose',
        },
    },
    'loggers': {
        'performance': {
            'handlers': ['performance_file'],
            'level': 'INFO',
            'propagate': True,
        },
    },
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
    },
}

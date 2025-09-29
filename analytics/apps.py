from django.apps import AppConfig


class AnalyticsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'analytics'

    def ready(self):
        """
        Initialisation de l'application Analytics
        Enregistre les signaux pour le calcul automatique des KPI
        """
        try:
            # Importer les signaux pour les enregistrer
            from . import signals

            # Log de l'initialisation
            import logging
            logger = logging.getLogger(__name__)
            logger.info("📊 Analytics app ready - Signaux KPI enregistrés")

        except ImportError as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"❌ Erreur lors de l'initialisation des signaux KPI: {e}")

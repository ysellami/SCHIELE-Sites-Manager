"""
Commande Django pour calculer manuellement les KPI du dashboard
"""

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from analytics.kpi_calculator import KPICalculator
from analytics.signals import force_kpi_recalculation, get_kpi_status
from analytics.models import DashboardKPI, KPICalculationLog


class Command(BaseCommand):
    help = 'Calcule les KPI du dashboard'

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force le recalcul même si les KPI sont récents',
        )
        
        parser.add_argument(
            '--status',
            action='store_true',
            help='Affiche le statut des KPI sans les recalculer',
        )
        
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Supprime tous les KPI existants avant le recalcul',
        )
        
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Affichage détaillé',
        )

    def handle(self, *args, **options):
        """Point d'entrée principal de la commande"""
        
        if options['status']:
            self.show_status()
            return
        
        if options['clear']:
            self.clear_kpis()
        
        if options['force']:
            self.force_recalculate()
        else:
            self.calculate_kpis()
        
        if options['verbose']:
            self.show_detailed_results()

    def show_status(self):
        """Affiche le statut actuel des KPI"""
        self.stdout.write(self.style.HTTP_INFO("📊 STATUT DES KPI"))
        self.stdout.write("=" * 50)
        
        status = get_kpi_status()
        
        # Statut global
        status_color = {
            'healthy': self.style.SUCCESS,
            'partial': self.style.WARNING,
            'stale': self.style.WARNING,
            'invalid': self.style.ERROR,
            'empty': self.style.NOTICE,
            'error': self.style.ERROR
        }.get(status['status'], self.style.NOTICE)
        
        self.stdout.write(f"Statut: {status_color(status['status'].upper())}")
        self.stdout.write(f"Message: {status['message']}")
        
        if status['last_update']:
            self.stdout.write(f"Dernière MAJ: {status['last_update'].strftime('%Y-%m-%d %H:%M:%S')}")
        
        self.stdout.write(f"Total KPI: {status['total_kpis']}")
        self.stdout.write(f"KPI valides: {status['valid_kpis']}")
        self.stdout.write(f"KPI obsolètes: {status['stale_kpis']}")
        
        # Détail des KPI
        if status.get('kpis'):
            self.stdout.write("\n📋 DÉTAIL DES KPI:")
            self.stdout.write("-" * 50)
            
            for kpi in status['kpis']:
                status_icon = "✅" if kpi['is_valid'] and not kpi['is_stale'] else "⚠️" if kpi['is_valid'] else "❌"
                self.stdout.write(f"{status_icon} {kpi['display_name']}: {kpi['value']}")
                
                if kpi['error_message']:
                    self.stdout.write(f"   Erreur: {kpi['error_message']}")

    def clear_kpis(self):
        """Supprime tous les KPI existants"""
        self.stdout.write(self.style.WARNING("🗑️  Suppression des KPI existants..."))
        
        count = DashboardKPI.objects.count()
        DashboardKPI.objects.all().delete()
        
        self.stdout.write(self.style.SUCCESS(f"✅ {count} KPI supprimés"))

    def force_recalculate(self):
        """Force le recalcul des KPI"""
        self.stdout.write(self.style.HTTP_INFO("🔄 RECALCUL FORCÉ DES KPI"))
        self.stdout.write("=" * 50)
        
        result = force_kpi_recalculation(triggered_by="management_command_force")
        
        if result['success']:
            self.stdout.write(self.style.SUCCESS(f"✅ {result['message']}"))
            
            data = result['data']
            self.stdout.write(f"KPI mis à jour: {data['success_count']}")
            self.stdout.write(f"Erreurs: {data['error_count']}")
            
            if data['errors']:
                self.stdout.write(self.style.ERROR("Erreurs détectées:"))
                for error in data['errors']:
                    self.stdout.write(f"  - {error}")
        else:
            self.stdout.write(self.style.ERROR(f"❌ {result['message']}"))
            raise CommandError("Échec du recalcul forcé")

    def calculate_kpis(self):
        """Calcule les KPI normalement"""
        self.stdout.write(self.style.HTTP_INFO("🔄 CALCUL DES KPI"))
        self.stdout.write("=" * 50)
        
        calculator = KPICalculator()
        result = calculator.calculate_all_kpis(triggered_by="management_command")
        
        if result['success']:
            self.stdout.write(self.style.SUCCESS(f"✅ Calcul réussi en {result['duration']:.2f}s"))
            self.stdout.write(f"KPI mis à jour: {result['success_count']}")
            
            if result['error_count'] > 0:
                self.stdout.write(self.style.WARNING(f"⚠️  {result['error_count']} erreurs détectées"))
                for error in result['errors']:
                    self.stdout.write(f"  - {error}")
        else:
            self.stdout.write(self.style.ERROR("❌ Échec du calcul"))
            for error in result['errors']:
                self.stdout.write(f"  - {error}")
            raise CommandError("Échec du calcul des KPI")

    def show_detailed_results(self):
        """Affiche les résultats détaillés"""
        self.stdout.write("\n📊 RÉSULTATS DÉTAILLÉS:")
        self.stdout.write("-" * 50)
        
        # Récupérer tous les KPI
        kpis = DashboardKPI.objects.filter(is_valid=True).order_by('kpi_type')
        
        if not kpis.exists():
            self.stdout.write(self.style.WARNING("Aucun KPI valide trouvé"))
            return
        
        # Grouper par catégorie
        categories = {
            'Sites': [kpi for kpi in kpis if kpi.kpi_type.startswith('sites_') or kpi.kpi_type == 'total_sites'],
            'Pourcentages': [kpi for kpi in kpis if kpi.kpi_type.startswith('pourcentage_') or kpi.kpi_type == 'avancement_moyen'],
            'Financiers': [kpi for kpi in kpis if kpi.kpi_type.startswith('budget_') or kpi.kpi_type.startswith('montant_') or kpi.kpi_type.startswith('taux_')],
            'Tâches': [kpi for kpi in kpis if kpi.kpi_type.startswith('taches_') or kpi.kpi_type == 'total_taches'],
            'Statuts': [kpi for kpi in kpis if kpi.kpi_type.startswith('statut_')]
        }
        
        for category, category_kpis in categories.items():
            if category_kpis:
                self.stdout.write(f"\n🏷️  {category}:")
                for kpi in category_kpis:
                    age_minutes = (timezone.now() - kpi.last_calculated).total_seconds() / 60
                    age_str = f"({age_minutes:.0f}min)" if age_minutes < 60 else f"({age_minutes/60:.1f}h)"
                    
                    self.stdout.write(f"  • {kpi.get_kpi_type_display()}: {kpi.get_display_value()} {age_str}")
        
        # Logs récents
        recent_logs = KPICalculationLog.objects.order_by('-created_at')[:5]
        if recent_logs:
            self.stdout.write(f"\n📝 LOGS RÉCENTS:")
            for log in recent_logs:
                status_icon = "✅" if log.error_count == 0 else "⚠️"
                self.stdout.write(f"  {status_icon} {log.created_at.strftime('%Y-%m-%d %H:%M:%S')} - "
                                f"{log.get_calculation_type_display()} - "
                                f"{log.success_count} succès, {log.error_count} erreurs - "
                                f"{log.total_duration:.2f}s")

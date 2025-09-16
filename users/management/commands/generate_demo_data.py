from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
import sys
import os

# Ajouter le répertoire fixtures au path
fixtures_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), 'fixtures')
sys.path.append(fixtures_path)

from demo_data_generator import DemoDataGenerator

User = get_user_model()


class Command(BaseCommand):
    help = 'Génère des données de démonstration pour l\'application Station FollowUp ONEE'

    def add_arguments(self, parser):
        parser.add_argument(
            '--users',
            type=int,
            default=50,
            help='Nombre d\'utilisateurs à créer (défaut: 50)'
        )
        parser.add_argument(
            '--sites',
            type=int,
            default=160,
            help='Nombre de sites à créer (défaut: 160)'
        )
        parser.add_argument(
            '--tasks',
            type=int,
            default=500,
            help='Nombre de tâches à créer (défaut: 500)'
        )
        parser.add_argument(
            '--documents',
            type=int,
            default=200,
            help='Nombre de documents à créer (défaut: 200)'
        )
        parser.add_argument(
            '--factures',
            type=int,
            default=100,
            help='Nombre de factures à créer (défaut: 100)'
        )
        parser.add_argument(
            '--notifications',
            type=int,
            default=50,
            help='Nombre de notifications à créer (défaut: 50)'
        )
        parser.add_argument(
            '--all',
            action='store_true',
            help='Générer toutes les données avec les valeurs par défaut'
        )

    def handle(self, *args, **options):
        generator = DemoDataGenerator()
        
        self.stdout.write(
            self.style.SUCCESS('🎯 GÉNÉRATION DES DONNÉES DE DÉMONSTRATION')
        )
        self.stdout.write('=' * 60)
        
        if options['all']:
            results = generator.generate_all_demo_data()
            
            self.stdout.write('\n' + '=' * 60)
            self.stdout.write(
                self.style.SUCCESS('📊 RÉSUMÉ DE LA GÉNÉRATION')
            )
            self.stdout.write('=' * 60)
            
            total_created = 0
            for category, count in results.items():
                self.stdout.write(f"  {category.capitalize():<15}: {count:>6} créé(s)")
                total_created += count
            
            self.stdout.write('-' * 40)
            self.stdout.write(f"  {'TOTAL':<15}: {total_created:>6} éléments")
            
            self.stdout.write(
                self.style.SUCCESS('\n🎉 Génération terminée avec succès!')
            )
        else:
            # Génération sélective
            if options['users']:
                generator.generate_users(options['users'])
            
            if options['sites']:
                generator.generate_sites(options['sites'])
                generator.generate_budgets()
            
            if options['tasks']:
                generator.generate_tasks(options['tasks'])
            
            if options['documents']:
                generator.generate_documents(options['documents'])
            
            if options['factures']:
                generator.generate_factures(options['factures'])
            
            if options['notifications']:
                generator.generate_notifications(options['notifications'])
            
            self.stdout.write(
                self.style.SUCCESS('✅ Génération sélective terminée!')
            )

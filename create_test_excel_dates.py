#!/usr/bin/env python
"""
Création d'un fichier Excel de test avec des dates au format français DD/MM/YYYY
"""

import os
import django
from datetime import datetime, date

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'station_followup.settings')
django.setup()

def create_test_excel():
    """Crée un fichier Excel de test avec des dates françaises"""
    
    try:
        import pandas as pd
        from openpyxl import Workbook
        from openpyxl.styles import Font, Alignment
        
        print("📊 CRÉATION FICHIER EXCEL TEST - DATES FRANÇAISES")
        print("=" * 55)
        
        # Données de test avec dates françaises
        data = {
            'Nom du site': [
                'Station Test 1',
                'Station Test 2', 
                'Station Test 3',
                'Station Test 4',
                'Station Test 5'
            ],
            'Région': [
                'Casablanca-Settat',
                'Rabat-Salé-Kénitra',
                'Marrakech-Safi',
                'Fès-Meknès',
                'Tanger-Tétouan-Al Hoceima'
            ],
            'Province': [
                'Casablanca',
                'Rabat',
                'Marrakech',
                'Fès',
                'Tanger'
            ],
            'Date d\'OS': [
                '15/01/2024',
                '28/02/2024',
                '10/03/2024',
                '05/04/2024',
                '20/05/2024'
            ],
            'Date dernier forage': [
                '20/01/2024',
                '05/03/2024',
                '15/03/2024',
                '10/04/2024',
                '25/05/2024'
            ],
            'Date début contractuelle': [
                '01/02/2024',
                '01/03/2024',
                '01/04/2024',
                '01/05/2024',
                '01/06/2024'
            ],
            'Date fin contractuelle': [
                '31/12/2024',
                '31/12/2024',
                '31/12/2024',
                '31/12/2024',
                '31/12/2024'
            ],
            'Type de station': [
                'Dessalement',
                'Déminéralisation',
                'Dessalement',
                'Déminéralisation',
                'Dessalement'
            ],
            'Capacité (m³/j)': [
                1000,
                500,
                2000,
                750,
                1500
            ],
            'Statut': [
                'En cours',
                'Planifié',
                'En cours',
                'Terminé',
                'Planifié'
            ]
        }
        
        # Créer le DataFrame
        df = pd.DataFrame(data)
        
        # Sauvegarder en Excel
        filename = 'test_import_dates_francaises.xlsx'
        
        with pd.ExcelWriter(filename, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Sites', index=False)
            
            # Accéder au workbook et worksheet pour le formatage
            workbook = writer.book
            worksheet = writer.sheets['Sites']
            
            # Formatage des en-têtes
            header_font = Font(bold=True, color='FFFFFF')
            header_fill = openpyxl.styles.PatternFill(start_color='366092', end_color='366092', fill_type='solid')
            
            for cell in worksheet[1]:
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal='center', vertical='center')
            
            # Ajuster la largeur des colonnes
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                
                adjusted_width = min(max_length + 2, 50)
                worksheet.column_dimensions[column_letter].width = adjusted_width
        
        print(f"✅ Fichier créé: {filename}")
        print(f"📊 Données: {len(df)} sites de test")
        print(f"📅 Dates au format: DD/MM/YYYY")
        
        # Afficher un aperçu
        print(f"\n📋 APERÇU DES DONNÉES:")
        print("-" * 40)
        for i, row in df.head(3).iterrows():
            print(f"Site {i+1}: {row['Nom du site']}")
            print(f"  Date OS: {row['Date d\'OS']}")
            print(f"  Date forage: {row['Date dernier forage']}")
            print(f"  Région: {row['Région']} - {row['Province']}")
            print()
        
        print(f"🎯 UTILISATION:")
        print(f"  1. Aller sur http://127.0.0.1:8000/import-export/")
        print(f"  2. Sélectionner 'Import Sites'")
        print(f"  3. Charger le fichier: {filename}")
        print(f"  4. Vérifier que les dates sont correctement importées")
        
        return True
        
    except ImportError as e:
        print(f"❌ Pandas/openpyxl requis: {e}")
        return create_simple_csv_test()

def create_simple_csv_test():
    """Crée un fichier CSV simple pour les tests"""
    
    print("📄 CRÉATION FICHIER CSV TEST - DATES FRANÇAISES")
    print("=" * 50)
    
    csv_content = """Nom du site,Région,Province,Date d'OS,Date dernier forage,Date début contractuelle,Date fin contractuelle,Type de station,Capacité (m³/j),Statut
Station Test 1,Casablanca-Settat,Casablanca,15/01/2024,20/01/2024,01/02/2024,31/12/2024,Dessalement,1000,En cours
Station Test 2,Rabat-Salé-Kénitra,Rabat,28/02/2024,05/03/2024,01/03/2024,31/12/2024,Déminéralisation,500,Planifié
Station Test 3,Marrakech-Safi,Marrakech,10/03/2024,15/03/2024,01/04/2024,31/12/2024,Dessalement,2000,En cours
Station Test 4,Fès-Meknès,Fès,05/04/2024,10/04/2024,01/05/2024,31/12/2024,Déminéralisation,750,Terminé
Station Test 5,Tanger-Tétouan-Al Hoceima,Tanger,20/05/2024,25/05/2024,01/06/2024,31/12/2024,Dessalement,1500,Planifié"""
    
    filename = 'test_import_dates_francaises.csv'
    
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(csv_content)
    
    print(f"✅ Fichier CSV créé: {filename}")
    print(f"📅 Dates au format: DD/MM/YYYY")
    print(f"📊 5 sites de test inclus")
    
    print(f"\n🎯 UTILISATION:")
    print(f"  1. Aller sur http://127.0.0.1:8000/import-export/")
    print(f"  2. Sélectionner 'Import Sites'") 
    print(f"  3. Charger le fichier: {filename}")
    print(f"  4. Vérifier que les dates sont correctement importées")
    
    return True

def main():
    """Fonction principale"""
    
    print("🚀 CRÉATION FICHIERS TEST - DATES FRANÇAISES")
    print("=" * 50)
    
    try:
        success = create_test_excel()
        if not success:
            print("⚠️ Fallback vers CSV")
            success = create_simple_csv_test()
        
        if success:
            print(f"\n🎉 FICHIER DE TEST CRÉÉ AVEC SUCCÈS !")
            print(f"\n📝 PROCHAINES ÉTAPES:")
            print(f"  1. Serveur Django en cours: http://127.0.0.1:8000/")
            print(f"  2. Tester l'import avec le fichier créé")
            print(f"  3. Vérifier l'affichage des dates en français")
            print(f"  4. Tester l'export pour validation round-trip")
            
            return True
        else:
            print(f"❌ Échec de création du fichier de test")
            return False
            
    except Exception as e:
        print(f"❌ Erreur inattendue: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    try:
        success = main()
        exit(0 if success else 1)
    except Exception as e:
        print(f"❌ Erreur: {e}")
        exit(1)

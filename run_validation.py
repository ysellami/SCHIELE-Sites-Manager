#!/usr/bin/env python
"""
Script d'exécution rapide pour la validation d'intégrité d'import Excel
"""

import os
import sys

# Ajouter le répertoire du projet au path Python
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

# Importer et exécuter le validateur
from validate_import_integrity import ImportIntegrityValidator

def main():
    print("🔍 VALIDATION D'INTÉGRITÉ D'IMPORT EXCEL")
    print("="*50)
    
    # Chercher le fichier Excel
    excel_files = [
        "import2-26Sept-2025 Clean.xlsx",
        "import2-26Sept-2025Clean.xlsx", 
        "import2-26Sept-2025.xlsx",
        "import_sites.xlsx"
    ]
    
    excel_file = None
    for filename in excel_files:
        if os.path.exists(filename):
            excel_file = filename
            break
    
    if not excel_file:
        print("❌ Aucun fichier Excel trouvé")
        print("   Fichiers recherchés:")
        for filename in excel_files:
            print(f"   - {filename}")
        print("\n💡 Placez votre fichier Excel dans le répertoire courant")
        return
    
    print(f"📁 Fichier Excel trouvé: {excel_file}")
    
    # Exécuter la validation
    validator = ImportIntegrityValidator(excel_file)
    success = validator.executer_validation()
    
    if success:
        print("\n🎉 Validation terminée avec succès !")
        print("📄 Consultez le fichier 'rapport_integrite_import.json' pour les détails")
    else:
        print("\n❌ Validation échouée")

if __name__ == "__main__":
    main()

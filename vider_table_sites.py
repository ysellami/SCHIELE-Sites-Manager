#!/usr/bin/env python
"""
Script pour vider complètement la table des sites
"""

import os
import sys
import django

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'station_followup.settings')
django.setup()

from sites.models import Site
from analytics.models import DashboardKPI

def vider_table_sites():
    """
    Vide complètement la table des sites
    """
    print("🗑️ VIDAGE COMPLET DE LA TABLE DES SITES")
    print("="*60)
    
    # Compter les sites avant suppression
    sites_avant = Site.objects.count()
    print(f"📊 Sites avant suppression: {sites_avant}")
    
    if sites_avant == 0:
        print("✅ Table déjà vide")
        return True
    
    # Demander confirmation
    print(f"⚠️ ATTENTION: Vous allez supprimer {sites_avant} sites")
    confirmation = input("Tapez 'OUI' pour confirmer la suppression: ")
    
    if confirmation.upper() != 'OUI':
        print("❌ Suppression annulée")
        return False
    
    # Supprimer tous les sites
    try:
        sites_supprimes = Site.objects.all().delete()
        print(f"✅ Sites supprimés: {sites_supprimes[0]} enregistrements")
        
        # Vérifier que la table est vide
        sites_apres = Site.objects.count()
        print(f"📊 Sites après suppression: {sites_apres}")
        
        if sites_apres == 0:
            print("✅ Table complètement vidée")
            
            # Supprimer aussi les KPI pour un redémarrage propre
            kpi_supprimes = DashboardKPI.objects.all().delete()
            print(f"🗑️ KPI supprimés: {kpi_supprimes[0]} enregistrements")
            
            return True
        else:
            print(f"❌ Erreur: {sites_apres} sites restants")
            return False
            
    except Exception as e:
        print(f"❌ Erreur lors de la suppression: {e}")
        return False

def main():
    """
    Fonction principale
    """
    print("🗑️ SCRIPT DE VIDAGE DE LA TABLE DES SITES")
    print("="*80)
    
    success = vider_table_sites()
    
    if success:
        print("\n🎯 RÉSULTAT:")
        print("✅ Table des sites complètement vidée")
        print("✅ KPI supprimés pour redémarrage propre")
        print("✅ Prêt pour un nouvel import")
        print("\n📋 PROCHAINES ÉTAPES:")
        print("1. Aller sur http://127.0.0.1:8000/import-export/")
        print("2. Importer le fichier: import2-26Sept-2025 Clean.xlsx")
        print("3. Surveiller les messages d'erreur")
        print("4. Valider avec validation_systeme_complet.py")
    else:
        print("\n❌ ÉCHEC DU VIDAGE")
        print("Vérifiez les erreurs ci-dessus")
    
    return success

if __name__ == "__main__":
    main()

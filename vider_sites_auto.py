#!/usr/bin/env python
"""
Script pour vider automatiquement la table sites_site (sans confirmation)
"""

import os
import sys
import django

def setup_django():
    """Configure Django"""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'station_followup.settings')
    django.setup()

def vider_table_sites_auto():
    """Vider automatiquement la table sites_site"""
    print("🗑️  Vidage automatique de la table sites_site")
    print("=" * 50)
    
    setup_django()
    
    from sites.models import Site
    
    # 1. Compter les sites actuels
    nb_sites_avant = Site.objects.count()
    print(f"📊 Nombre de sites actuels: {nb_sites_avant}")
    
    if nb_sites_avant == 0:
        print("✅ La table est déjà vide!")
        return True
    
    # 2. Supprimer tous les sites (sans confirmation)
    print(f"\n🗑️  Suppression automatique de {nb_sites_avant} sites...")
    try:
        deleted_count, deleted_details = Site.objects.all().delete()
        
        print(f"✅ {deleted_count} enregistrements supprimés")
        if deleted_details:
            for model, count in deleted_details.items():
                print(f"   - {model}: {count}")
        
        # 3. Vérification
        nb_sites_apres = Site.objects.count()
        print(f"📊 Nombre de sites après suppression: {nb_sites_apres}")
        
        if nb_sites_apres == 0:
            print("🎉 Table sites_site vidée avec succès!")
        else:
            print(f"⚠️  Il reste encore {nb_sites_apres} sites")
        
        return True
        
    except Exception as e:
        print(f"❌ Erreur lors de la suppression: {e}")
        return False

if __name__ == '__main__':
    vider_table_sites_auto()

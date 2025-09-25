#!/usr/bin/env python
"""
Script pour vider la table sites_site
"""

import os
import sys
import django

def setup_django():
    """Configure Django"""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'station_followup.settings')
    django.setup()

def vider_table_sites():
    """Vider la table sites_site"""
    print("🗑️  Vidage de la table sites_site")
    print("=" * 40)
    
    setup_django()
    
    from sites.models import Site
    
    # 1. Compter les sites actuels
    nb_sites_avant = Site.objects.count()
    print(f"📊 Nombre de sites actuels: {nb_sites_avant}")
    
    if nb_sites_avant == 0:
        print("✅ La table est déjà vide!")
        return True
    
    # 2. Demander confirmation
    print(f"\n⚠️  ATTENTION: Vous allez supprimer {nb_sites_avant} sites!")
    print("Cette action est IRRÉVERSIBLE!")
    
    # Pour un script automatique, on peut forcer la suppression
    # Décommentez la ligne suivante pour forcer sans confirmation
    # confirmation = 'oui'
    
    confirmation = input("\nTapez 'oui' pour confirmer la suppression: ").lower().strip()
    
    if confirmation != 'oui':
        print("❌ Suppression annulée")
        return False
    
    # 3. Supprimer tous les sites
    print("\n🗑️  Suppression en cours...")
    try:
        # Méthode 1: Suppression par lot (plus efficace)
        deleted_count, deleted_details = Site.objects.all().delete()
        
        print(f"✅ {deleted_count} enregistrements supprimés")
        if deleted_details:
            for model, count in deleted_details.items():
                print(f"   - {model}: {count}")
        
        # 4. Vérification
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

def main():
    """Fonction principale"""
    try:
        success = vider_table_sites()
        if success:
            print("\n✅ SUCCÈS: Table sites_site vidée!")
        else:
            print("\n❌ ÉCHEC: Problème lors du vidage")
            sys.exit(1)
    except Exception as e:
        print(f"\n💥 ERREUR CRITIQUE: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()

#!/usr/bin/env python
"""
Script pour vérifier les commentaires dans les données importées
"""

import os
import sys
import django

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'station_followup.settings')
django.setup()

from sites.models import Site
import pandas as pd

def verifier_commentaires_excel():
    """
    Vérifie les commentaires dans le fichier Excel
    """
    print("🔍 VÉRIFICATION DES COMMENTAIRES DANS EXCEL")
    print("="*60)
    
    excel_file = "import2-26Sept-2025 Clean_CORRIGE.xlsx"
    
    if not os.path.exists(excel_file):
        print(f"❌ Fichier Excel non trouvé: {excel_file}")
        return False
    
    # Charger le fichier Excel
    df = pd.read_excel(excel_file)
    
    # Vérifier la colonne Commentaires
    if 'Commentaires' not in df.columns:
        print("❌ Colonne 'Commentaires' non trouvée dans Excel")
        return False
    
    commentaires_non_vides = df[df['Commentaires'].notna() & (df['Commentaires'] != '')]
    
    print(f"📊 Total lignes Excel: {len(df)}")
    print(f"📊 Lignes avec commentaires: {len(commentaires_non_vides)}")
    
    if len(commentaires_non_vides) > 0:
        print(f"\n📝 EXEMPLES DE COMMENTAIRES DANS EXCEL:")
        for i, (index, row) in enumerate(commentaires_non_vides.head(5).iterrows()):
            commentaire = str(row['Commentaires'])
            code_station = row.get('code_station', 'N/A')
            print(f"   {i+1}. Station {code_station}:")
            print(f"      Longueur: {len(commentaire)} caractères")
            print(f"      Contenu: {commentaire[:100]}{'...' if len(commentaire) > 100 else ''}")
            print()
    else:
        print("⚠️ Aucun commentaire trouvé dans le fichier Excel")
    
    return len(commentaires_non_vides) > 0

def verifier_commentaires_base():
    """
    Vérifie les commentaires dans la base de données
    """
    print("🔍 VÉRIFICATION DES COMMENTAIRES EN BASE")
    print("="*60)
    
    sites_avec_commentaires = Site.objects.filter(commentaires__isnull=False).exclude(commentaires='')
    total_sites = Site.objects.count()
    
    print(f"📊 Total sites en base: {total_sites}")
    print(f"📊 Sites avec commentaires: {sites_avec_commentaires.count()}")
    
    if sites_avec_commentaires.exists():
        print(f"\n📝 EXEMPLES DE COMMENTAIRES EN BASE:")
        for i, site in enumerate(sites_avec_commentaires[:5]):
            commentaire = site.commentaires
            print(f"   {i+1}. Station {site.code_station}:")
            print(f"      Longueur: {len(commentaire)} caractères")
            print(f"      Contenu: {commentaire[:100]}{'...' if len(commentaire) > 100 else ''}")
            print()
        
        # Vérifier s'il y a des commentaires tronqués
        commentaires_longs = sites_avec_commentaires.filter(commentaires__regex=r'.{200,}')
        print(f"📊 Commentaires longs (>200 chars): {commentaires_longs.count()}")
        
        if commentaires_longs.exists():
            print(f"\n📝 COMMENTAIRES LONGS:")
            for site in commentaires_longs[:3]:
                print(f"   Station {site.code_station}: {len(site.commentaires)} caractères")
    else:
        print("⚠️ Aucun commentaire trouvé en base de données")
    
    return sites_avec_commentaires.exists()

def comparer_commentaires():
    """
    Compare les commentaires entre Excel et base de données
    """
    print("🔍 COMPARAISON EXCEL ↔ BASE DE DONNÉES")
    print("="*60)
    
    excel_file = "import2-26Sept-2025 Clean_CORRIGE.xlsx"
    
    if not os.path.exists(excel_file):
        print(f"❌ Fichier Excel non trouvé")
        return False
    
    df = pd.read_excel(excel_file)
    
    # Comparer quelques sites
    sites_a_comparer = df[df['Commentaires'].notna() & (df['Commentaires'] != '')].head(3)
    
    if len(sites_a_comparer) == 0:
        print("⚠️ Aucun commentaire à comparer")
        return True
    
    print(f"📊 Comparaison de {len(sites_a_comparer)} sites:")
    
    for _, row in sites_a_comparer.iterrows():
        code_station = row.get('code_station')
        commentaire_excel = str(row.get('Commentaires', ''))
        
        try:
            site = Site.objects.get(code_station=code_station)
            commentaire_base = site.commentaires or ''
            
            print(f"\n🔍 Station {code_station}:")
            print(f"   Excel: {len(commentaire_excel)} chars - {commentaire_excel[:50]}...")
            print(f"   Base:  {len(commentaire_base)} chars - {commentaire_base[:50]}...")
            
            if commentaire_excel.strip() == commentaire_base.strip():
                print(f"   ✅ Identiques")
            else:
                print(f"   ❌ Différents")
                if len(commentaire_base) < len(commentaire_excel):
                    print(f"   ⚠️ Possible troncature: {len(commentaire_excel) - len(commentaire_base)} chars perdus")
        
        except Site.DoesNotExist:
            print(f"   ❌ Site {code_station} non trouvé en base")
    
    return True

def main():
    """
    Fonction principale
    """
    print("🔍 VÉRIFICATION COMPLÈTE DES COMMENTAIRES")
    print("="*80)
    
    # 1. Vérifier Excel
    excel_ok = verifier_commentaires_excel()
    
    print()
    
    # 2. Vérifier base de données
    base_ok = verifier_commentaires_base()
    
    print()
    
    # 3. Comparer
    if excel_ok and base_ok:
        comparer_commentaires()
    
    print(f"\n🎯 RÉSULTATS:")
    print(f"   Excel a des commentaires: {'✅' if excel_ok else '❌'}")
    print(f"   Base a des commentaires: {'✅' if base_ok else '❌'}")
    
    if not excel_ok:
        print("📋 RECOMMANDATION: Vérifier si la colonne 'Commentaires' existe dans Excel")
    elif not base_ok:
        print("📋 RECOMMANDATION: Vérifier l'import des commentaires")
    else:
        print("📋 RECOMMANDATION: Vérifier l'affichage des commentaires dans les templates")

if __name__ == "__main__":
    main()

#!/usr/bin/env python
"""
Script pour nettoyer proprement le fichier views.py
"""

def nettoyer_views():
    """Nettoyer le fichier views.py en supprimant l'ancien système d'import"""
    
    print("🧹 Nettoyage du fichier views.py")
    print("=" * 40)
    
    # Lire le fichier
    with open('import_export/views.py', 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    print(f"📄 Fichier original: {len(lines)} lignes")
    
    # Fonctions à supprimer (avec leurs lignes approximatives)
    functions_to_remove = [
        ('import_list', 98, 131),
        ('import_detail', 133, 147), 
        ('create_import', 150, 199),
        ('download_import_errors', 1085, 1109),
        ('_process_import', 222, 250),
        ('_process_excel_import', 252, 283),
        ('_process_csv_import', 284, 315),
        ('_import_sites_from_rows', 316, 439),
        ('_process_json_import', 440, 460)
    ]
    
    # Marquer les lignes à supprimer
    lines_to_remove = set()
    
    for func_name, start, end in functions_to_remove:
        print(f"🗑️  Marquage pour suppression: {func_name} (lignes {start}-{end})")
        for line_num in range(start-1, end):  # -1 car les listes sont 0-indexées
            if line_num < len(lines):
                lines_to_remove.add(line_num)
    
    # Créer le nouveau contenu
    new_lines = []
    removed_count = 0
    
    for i, line in enumerate(lines):
        if i not in lines_to_remove:
            new_lines.append(line)
        else:
            removed_count += 1
    
    print(f"✅ {removed_count} lignes supprimées")
    print(f"📄 Nouveau fichier: {len(new_lines)} lignes")
    
    # Nettoyer les lignes vides multiples
    cleaned_lines = []
    prev_empty = False
    
    for line in new_lines:
        is_empty = line.strip() == ''
        if not (is_empty and prev_empty):  # Éviter les lignes vides multiples
            cleaned_lines.append(line)
        prev_empty = is_empty
    
    print(f"📄 Après nettoyage: {len(cleaned_lines)} lignes")
    
    # Sauvegarder le fichier nettoyé
    with open('import_export/views_cleaned.py', 'w', encoding='utf-8') as f:
        f.writelines(cleaned_lines)
    
    print("✅ Fichier nettoyé sauvegardé: import_export/views_cleaned.py")
    
    return len(lines), len(cleaned_lines), removed_count

def main():
    """Fonction principale"""
    try:
        original_lines, new_lines, removed_lines = nettoyer_views()
        
        print("\n" + "=" * 40)
        print("📊 Résumé du nettoyage")
        print("=" * 40)
        print(f"Lignes originales: {original_lines}")
        print(f"Lignes supprimées: {removed_lines}")
        print(f"Lignes finales: {new_lines}")
        print(f"Réduction: {removed_lines/original_lines*100:.1f}%")
        
        print("\n💡 Prochaines étapes:")
        print("1. Vérifiez le fichier: import_export/views_cleaned.py")
        print("2. Si OK, remplacez: copy import_export\\views_cleaned.py import_export\\views.py")
        print("3. Mettez à jour les URLs")
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()

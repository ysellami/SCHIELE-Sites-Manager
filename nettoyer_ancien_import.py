#!/usr/bin/env python
"""
Script pour nettoyer l'ancien système d'import et garder seulement le nouveau
"""

def analyser_views():
    """Analyser le fichier views.py pour identifier les fonctions à supprimer"""
    
    print("🔍 Analyse du fichier views.py")
    print("=" * 50)
    
    with open('import_export/views.py', 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    # Fonctions de l'ancien système à supprimer
    old_functions = [
        'import_list',
        'import_detail', 
        'create_import',
        'download_import_errors'
    ]
    
    # Fonctions du nouveau système à garder
    new_functions = [
        'site_import_list',
        'site_import_create',
        'site_import_detail',
        'site_import_analyze',
        'site_import_validate', 
        'site_import_execute',
        'site_import_download_rapport',
        'site_import_download_erreurs',
        'site_import_api_status'
    ]
    
    print("🗑️  Fonctions de l'ancien système (à supprimer):")
    for func in old_functions:
        print(f"   - {func}")
    
    print("\n✅ Fonctions du nouveau système (à garder):")
    for func in new_functions:
        print(f"   - {func}")
    
    # Trouver les lignes de début et fin de chaque fonction
    function_ranges = {}
    current_function = None
    function_start = 0
    indent_level = 0
    
    for i, line in enumerate(lines, 1):
        stripped = line.strip()
        
        # Détecter le début d'une fonction
        if stripped.startswith('def '):
            if current_function:
                # Fin de la fonction précédente
                function_ranges[current_function] = (function_start, i-1)
            
            # Nouvelle fonction
            func_name = stripped.split('(')[0].replace('def ', '')
            current_function = func_name
            function_start = i
            indent_level = len(line) - len(line.lstrip())
        
        # Détecter la fin d'une fonction (nouvelle fonction ou classe au même niveau)
        elif current_function and (stripped.startswith('def ') or stripped.startswith('class ') or 
                                 (stripped and len(line) - len(line.lstrip()) <= indent_level and 
                                  not line.startswith(' ') and not line.startswith('\t'))):
            if not stripped.startswith('def '):
                function_ranges[current_function] = (function_start, i-1)
                current_function = None
    
    # Dernière fonction
    if current_function:
        function_ranges[current_function] = (function_start, len(lines))
    
    print(f"\n📊 Fonctions détectées: {len(function_ranges)}")
    
    # Identifier les fonctions à supprimer
    to_remove = []
    for func_name in old_functions:
        if func_name in function_ranges:
            start, end = function_ranges[func_name]
            to_remove.append((func_name, start, end))
            print(f"   🗑️  {func_name}: lignes {start}-{end}")
    
    return to_remove

def main():
    """Fonction principale"""
    print("🧹 Nettoyage de l'ancien système d'import")
    print("=" * 60)
    
    # Analyser seulement pour l'instant
    to_remove = analyser_views()
    
    print(f"\n📋 Résumé:")
    print(f"   - {len(to_remove)} fonctions de l'ancien système détectées")
    print(f"   - Prêt pour suppression")
    
    print("\n💡 Pour effectuer le nettoyage:")
    print("   1. Sauvegardez d'abord le fichier views.py")
    print("   2. Exécutez les suppressions manuellement")
    print("   3. Mettez à jour les URLs")
    print("   4. Supprimez les templates non utilisés")

if __name__ == '__main__':
    main()

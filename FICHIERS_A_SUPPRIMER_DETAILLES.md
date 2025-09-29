# 🗑️ LISTE DÉTAILLÉE DES FICHIERS À SUPPRIMER

## ✅ **VÉRIFICATION DES DÉPENDANCES EFFECTUÉE**

**Résultat** : Aucun des scripts de développement n'est importé ou utilisé dans les modules Django principaux.
**Sécurité** : Suppression sans risque pour le fonctionnement de l'application.

---

## 📋 **FICHIERS À SUPPRIMER PAR CATÉGORIE**

### **1. Scripts de Test et Débogage (19 fichiers)**

#### **Scripts d'Analyse Excel**
```bash
❌ analyser_colonnes_excel.py                    # Analyse colonnes Excel
❌ analyze_excel_mapping.py                      # Analyse mapping Excel->Django  
❌ analyze_excel_structure.py                    # Analyse structure Excel
```

#### **Scripts de Diagnostic**
```bash
❌ diagnostic_import_errors.py                   # Diagnostic erreurs import
❌ diagnostic_import_excel.py                    # Diagnostic complet Excel
```

#### **Scripts de Test Unitaire**
```bash
❌ test_dashboard_coherence.py                   # Test cohérence dashboard
❌ test_dates_francaises.py                      # Test dates françaises
❌ test_import_champs_complets.py                # Test champs complets
❌ test_import_corrected.py                      # Test import corrigé
❌ test_import_dates_corrected.py                # Test dates corrigées
❌ test_validator_with_errors.py                 # Test validateur erreurs
❌ tester_kpi_commentaires.py                    # Test KPI commentaires
```

#### **Scripts de Validation**
```bash
❌ validate_import_integrity.py                  # Validation intégrité import
❌ validation_systeme_complet.py                 # Validation système complet
❌ verifier_commentaires.py                      # Vérification commentaires
❌ verify_dates_import.py                        # Vérification dates import
```

#### **Scripts Utilitaires Développement**
```bash
❌ create_test_excel_dates.py                    # Création Excel test dates
❌ vider_table_sites.py                          # Vidage table sites (dev)
```

### **2. Scripts de Correction Ponctuelle (8 fichiers)**

```bash
❌ correction_import_profondeur.py               # Correction profonde import
❌ corriger_donnees_existantes.py                # Correction données existantes
❌ corriger_fichier_excel.py                     # Correction fichier Excel
❌ finaliser_corrections.py                      # Finalisation corrections
❌ fix_dates_mapping.py                          # Correction mapping dates
❌ import_direct_excel.py                        # Import direct Excel
❌ reimport_with_corrected_dates.py              # Réimport dates corrigées
❌ run_validation.py                             # Exécution validation
```

### **3. Fichiers Excel Temporaires (25+ fichiers)**

#### **Fichiers Excel Racine**
```bash
❌ import2-26Sept-2025 Clean.xlsx                # Fichier import principal (copie)
❌ import2-26Sept-2025 Clean2.xlsx               # Version 2 du fichier
❌ import2-26Sept-2025 Clean_CORRIGE.xlsx        # Version corrigée
```

#### **Fichiers Media/Imports/Sites (12 fichiers)**
```bash
❌ media/imports/sites/import2-26Sept-2025.xlsx
❌ media/imports/sites/import2-26Sept-2025_Clean.xlsx
❌ media/imports/sites/import2-26Sept-2025_Clean_8Bbm7pZ.xlsx
❌ media/imports/sites/import2-26Sept-2025_Clean_aATyUjf.xlsx
❌ media/imports/sites/import2-26Sept-2025_TCnoc4f.xlsx
❌ media/imports/sites/importDataSites.xlsx
❌ media/imports/sites/importDataSites_MKghE8I.xlsx
❌ media/imports/sites/importDataSites_uJYj0zt.xlsx
❌ media/imports/sites/importDataSites_ZQeKGkg.xlsx
❌ media/imports/sites/test_import.xlsx
❌ media/imports/sites/test_import_QDlEXjG.xlsx
```

#### **Fichiers Media/Operations (12 fichiers)**
```bash
❌ media/operations/import2-26Sept-2025_Clean.xlsx
❌ media/operations/import2-26Sept-2025_Clean_7W1zAe4.xlsx
❌ media/operations/import2-26Sept-2025_Clean_AVeu5cx.xlsx
❌ media/operations/import2-26Sept-2025_Clean_dyBy96B.xlsx
❌ media/operations/import2-26Sept-2025_Clean_FeTUiu4.xlsx
❌ media/operations/import2-26Sept-2025_Clean_IhkaB93.xlsx
❌ media/operations/import2-26Sept-2025_Clean_IYYUL8y.xlsx
❌ media/operations/import2-26Sept-2025_Clean_J2d2HNC.xlsx
❌ media/operations/import2-26Sept-2025_Clean_jtPUm44.xlsx
❌ media/operations/import2-26Sept-2025_Clean_NL3kN8k.xlsx
❌ media/operations/import2-26Sept-2025_Clean_V4wA3F3.xlsx
❌ media/operations/import2-26Sept-2025_Clean_zVXpX3b.xlsx
❌ media/operations/test_dates_francaises.xlsx
❌ media/operations/test_dates_francaises_v2.xlsx
❌ media/operations/test_import.xlsx
❌ media/operations/test_recalcul_kpi.xlsx
```

### **4. Rapports JSON Temporaires (3 fichiers)**

```bash
❌ rapport_integrite_import.json                 # Rapport intégrité racine
❌ media/imports/sites/reports/rapport_import_17_20250926_113428.json
❌ media/imports/sites/reports/rapport_import_2_20250910_124308.json
```

### **5. Fichiers de Sauvegarde/Copies (2 fichiers)**

```bash
❌ static/db copy.sqlite3                        # Copie base de données
❌ Vue_d'Édition_Sites_Django_Créée__2025-09-29T11-27-22.json  # Export JSON temporaire
```

### **6. Fichiers Cache Python (__pycache__)**

```bash
❌ __pycache__/validate_import_integrity.cpython-313.pyc
❌ __pycache__/verify_dates_import.cpython-313.pyc
❌ Tous les autres fichiers .pyc dans les dossiers __pycache__/
```

---

## 📊 **STATISTIQUES DE SUPPRESSION**

| Catégorie | Nombre de fichiers | Taille estimée |
|-----------|-------------------|----------------|
| Scripts Python | 27 fichiers | ~2-5 MB |
| Fichiers Excel | 25+ fichiers | ~30-50 MB |
| Rapports JSON | 3 fichiers | ~1-2 MB |
| Sauvegardes | 2 fichiers | ~10-20 MB |
| Cache Python | 50+ fichiers | ~5-10 MB |
| **TOTAL** | **~107 fichiers** | **~50-90 MB** |

---

## ⚠️ **PRÉCAUTIONS AVANT SUPPRESSION**

### **Fichiers à Vérifier Manuellement**
1. **Vérifier qu'aucun script n'est en cours d'exécution**
2. **S'assurer que l'application fonctionne correctement**
3. **Faire une sauvegarde de la base de données** (db.sqlite3)

### **Ordre de Suppression Recommandé**
1. **Phase 1** : Cache Python (__pycache__)
2. **Phase 2** : Scripts de test et diagnostic
3. **Phase 3** : Fichiers Excel temporaires
4. **Phase 4** : Rapports JSON et sauvegardes
5. **Phase 5** : Scripts de correction ponctuelle

---

## 🚀 **COMMANDES DE SUPPRESSION**

### **Suppression Sécurisée par Lot**

```powershell
# Phase 1: Cache Python
Remove-Item -Recurse -Force "__pycache__"

# Phase 2: Scripts de test
Remove-Item "test_*.py", "diagnostic_*.py", "analyze_*.py", "validate_*.py", "verify_*.py"

# Phase 3: Scripts de correction
Remove-Item "correction_*.py", "corriger_*.py", "fix_*.py", "finaliser_*.py"

# Phase 4: Fichiers Excel temporaires
Remove-Item "import2-26Sept-2025*.xlsx"
Remove-Item -Recurse "media/imports/sites/*.xlsx"
Remove-Item -Recurse "media/operations/*.xlsx"

# Phase 5: Rapports et sauvegardes
Remove-Item "rapport_*.json"
Remove-Item "static/db copy.sqlite3"
Remove-Item "Vue_d'Édition_Sites_Django_Créée__*.json"
```

---

## ✅ **VÉRIFICATION POST-SUPPRESSION**

### **Tests à Effectuer**
1. **Démarrage application** : `python manage.py runserver`
2. **Accès dashboard** : http://127.0.0.1:8000/
3. **Test import** : Fonctionnalité import/export
4. **Test KPI** : Calcul des analytics
5. **Test CRUD sites** : Création/modification sites

### **Fichiers Essentiels à Conserver**
- ✅ Tous les fichiers dans `sites/`, `analytics/`, `import_export/`
- ✅ Templates de production dans `templates/`
- ✅ Configuration dans `station_followup/`
- ✅ Base de données `db.sqlite3`
- ✅ Documentation finale `*.md`

---

## 🎯 **RÉSULTAT ATTENDU**

**Avant nettoyage** : ~400+ fichiers
**Après nettoyage** : ~290 fichiers essentiels
**Réduction** : ~27% de fichiers en moins
**Gain espace** : 50-90 MB libérés
**Maintenabilité** : Considérablement améliorée

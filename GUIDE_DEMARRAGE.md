# 🚀 Guide de Démarrage - Station FollowUp Django

## ⚡ Démarrage Rapide

### **Méthode 1 : Script Automatique (Recommandé)**
```bash
# Double-cliquez sur le fichier ou exécutez :
.\start_django.bat
```

### **Méthode 2 : Ligne de commande**
```bash
# Naviguez vers le dossier du projet
cd "G:\Mon Drive\00 Perso\01 IA CODING\05 Station FollowUP Django"

# Utilisez l'environnement virtuel correct
venv_new\Scripts\python.exe manage.py runserver
```

### **Méthode 3 : PowerShell**
```powershell
# Exécutez le script PowerShell
.\start_django.ps1
```

## 🌐 URLs Importantes

Une fois le serveur démarré, accédez à :

- **🏠 Accueil** : http://127.0.0.1:8000/
- **🔑 Connexion** : http://127.0.0.1:8000/users/login/
- **📊 Dashboard** : http://127.0.0.1:8000/dashboard/
- **📁 Import Sites** : http://127.0.0.1:8000/import-export/sites/import/create/
- **⚙️ Administration** : http://127.0.0.1:8000/admin/

## 🔑 Connexion

**Identifiants par défaut :**
- **Utilisateur** : `admin@schiele.ma`
- **Mot de passe** : `admin123` (ou un des mots de passe testés)

## 📁 Module d'Import

### **Fonctionnalités disponibles :**
- ✅ Upload de fichiers Excel (.xlsx, .xls)
- ✅ Validation automatique des données
- ✅ Import en base de données
- ✅ Rapports détaillés d'erreurs
- ✅ Gestion des doublons

### **Format Excel requis :**
| Libellé | Région | Province | Type_de_traitement | Capacité_en_l/s | Chef_de_Projet | Responsable_Travaux | Commentaires |
|---------|--------|----------|-------------------|-----------------|----------------|-------------------|--------------|
| Station Test | Casablanca-Settat | Casablanca | Dessalement | 50.5 | Ahmed Benali | Mohamed Alami | Commentaire |

### **Fichier de test disponible :**
- `test_import_sites.xlsx` - Contient 5 sites d'exemple

## 🛠️ Résolution des Problèmes

### **Erreur "Couldn't import Django"**
```bash
# Utilisez toujours l'environnement virtuel correct :
venv_new\Scripts\python.exe manage.py [commande]

# Au lieu de :
python manage.py [commande]
```

### **Erreur de port occupé**
```bash
# Utilisez un autre port :
venv_new\Scripts\python.exe manage.py runserver 8001
```

### **Problème de base de données**
```bash
# Appliquez les migrations :
venv_new\Scripts\python.exe manage.py migrate
```

## 📊 Tests Disponibles

### **Test complet du module d'import :**
```bash
venv_new\Scripts\python.exe test_import_complet.py
```

### **Test de connexion :**
```bash
venv_new\Scripts\python.exe test_login_and_import.py
```

### **Diagnostic du système :**
```bash
venv_new\Scripts\python.exe test_import_module.py
```

## 🗂️ Structure du Projet

```
Station FollowUP Django/
├── 📁 import_export/          # Module d'import/export
│   ├── views.py              # Vues (nouveau système)
│   ├── models.py             # Modèles (SiteImportSession)
│   ├── services_simple.py    # Service d'import simplifié
│   └── urls.py               # URLs du module
├── 📁 sites/                 # Gestion des sites
├── 📁 templates/             # Templates HTML
├── 📁 media/                 # Fichiers uploadés
├── 📁 venv_new/              # Environnement virtuel
├── 🚀 start_django.bat       # Script de démarrage
├── 🚀 start_django.ps1       # Script PowerShell
└── 📊 test_*.py              # Scripts de test
```

## 🎯 Fonctionnalités Principales

- ✅ **Gestion des sites** : 160+ sites de dessalement/déminéralisation
- ✅ **Import Excel** : Module complet avec validation
- ✅ **Dashboard** : Statistiques et graphiques
- ✅ **Authentification** : Système de rôles
- ✅ **Rapports** : Export et analyse des données
- ✅ **Interface moderne** : Design responsive

## 📞 Support

En cas de problème :
1. Vérifiez que vous utilisez `venv_new\Scripts\python.exe`
2. Consultez les logs du serveur Django
3. Exécutez les scripts de diagnostic
4. Vérifiez les URLs et la connexion

---

**🎉 Le système Station FollowUp Django est maintenant opérationnel !**

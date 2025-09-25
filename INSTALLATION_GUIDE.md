# 🚀 **Guide d'Installation - SCHIELE SITE MANAGER**

## ❌ **Problème Rencontré**
```
ImportError: Couldn't import Django. Are you sure it's installed and available on your PYTHONPATH environment variable? Did you forget to activate a virtual environment?
```

## ✅ **Solutions Étape par Étape**

### **Solution 1 : Installation avec Environnement Virtuel (Recommandée)**

#### **1. Supprimer l'environnement virtuel existant (si problématique)**
```powershell
Remove-Item -Recurse -Force venv
```

#### **2. Créer un nouvel environnement virtuel**
```powershell
python -m venv venv
```

#### **3. Activer l'environnement virtuel**
**Sur Windows PowerShell :**
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
.\venv\Scripts\Activate.ps1
```

**Sur Windows Command Prompt :**
```cmd
venv\Scripts\activate.bat
```

#### **4. Vérifier l'activation**
```powershell
python --version
pip --version
```
Vous devriez voir `(venv)` au début de votre invite de commande.

#### **5. Mettre à jour pip**
```powershell
python -m pip install --upgrade pip
```

#### **6. Installer les dépendances**
```powershell
pip install -r requirements.txt
```

#### **7. Vérifier l'installation de Django**
```powershell
python -c "import django; print(django.get_version())"
```

#### **8. Lancer l'application**
```powershell
python manage.py migrate
python manage.py runserver
```

---

### **Solution 2 : Installation Globale (Alternative)**

Si l'environnement virtuel pose problème, vous pouvez installer globalement :

#### **1. Installer Django globalement**
```powershell
pip install Django==5.0.8
```

#### **2. Installer toutes les dépendances**
```powershell
pip install djangorestframework==3.15.2
pip install django-cors-headers==4.3.1
pip install django-extensions==3.2.3
pip install django-htmx==1.17.0
pip install django-widget-tweaks==1.5.0
pip install Pillow==10.0.1
pip install openpyxl==3.1.2
pip install reportlab==4.0.4
pip install python-decouple==3.8
pip install django-crispy-forms==2.1
pip install django-debug-toolbar==4.2.0
pip install geopy==2.4.0
```

#### **3. Tester Django**
```powershell
python -c "import django; print('Django installé:', django.get_version())"
```

#### **4. Lancer l'application**
```powershell
python manage.py migrate
python manage.py runserver
```

---

### **Solution 3 : Diagnostic et Réparation**

#### **1. Vérifier Python**
```powershell
python --version
where python
```

#### **2. Vérifier pip**
```powershell
pip --version
where pip
```

#### **3. Vérifier les modules installés**
```powershell
pip list | findstr Django
```

#### **4. Vérifier PYTHONPATH**
```powershell
python -c "import sys; print('\n'.join(sys.path))"
```

#### **5. Réinstaller pip si nécessaire**
```powershell
python -m ensurepip --upgrade
python -m pip install --upgrade pip
```

---

### **Solution 4 : Utilisation de Conda (Alternative)**

Si vous avez Anaconda/Miniconda installé :

#### **1. Créer un environnement conda**
```powershell
conda create -n schiele python=3.11
conda activate schiele
```

#### **2. Installer Django**
```powershell
conda install django=5.0.8
pip install -r requirements.txt
```

#### **3. Lancer l'application**
```powershell
python manage.py migrate
python manage.py runserver
```

---

## 🔧 **Dépannage Avancé**

### **Problème : PowerShell Execution Policy**
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### **Problème : Permissions Windows**
Exécuter PowerShell en tant qu'administrateur :
```powershell
Start-Process powershell -Verb runAs
```

### **Problème : Conflit de versions Python**
```powershell
# Utiliser une version spécifique de Python
py -3.11 -m venv venv
py -3.11 -m pip install -r requirements.txt
```

### **Problème : Cache pip corrompu**
```powershell
pip cache purge
pip install --no-cache-dir -r requirements.txt
```

---

## 📋 **Vérification Finale**

Une fois l'installation terminée, vérifiez que tout fonctionne :

### **1. Test des imports Django**
```powershell
python -c "
import django
import django.contrib.admin
import django.contrib.auth
print('✅ Django importé avec succès:', django.get_version())
"
```

### **2. Test de l'application**
```powershell
python manage.py check
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py runserver
```

### **3. Accès à l'application**
Ouvrez votre navigateur sur : **http://127.0.0.1:8000/**

---

## 🎯 **Commandes de Démarrage Rapide**

Une fois l'environnement configuré, utilisez ces commandes pour démarrer :

```powershell
# Activer l'environnement (si utilisé)
.\venv\Scripts\Activate.ps1

# Appliquer les migrations
python manage.py migrate

# Créer un superutilisateur (optionnel)
python manage.py createsuperuser

# Lancer le serveur
python manage.py runserver
```

---

## 📞 **Support**

Si le problème persiste :

1. **Vérifiez la version de Python** : Python 3.8+ requis
2. **Redémarrez votre terminal** après l'installation
3. **Vérifiez les variables d'environnement** Windows
4. **Essayez avec un nouveau terminal** PowerShell/CMD

### **Informations Système Utiles**
```powershell
python --version
pip --version
echo $env:PYTHONPATH
echo $env:PATH
```

**L'application SCHIELE SITE MANAGER devrait maintenant fonctionner correctement !** 🚀

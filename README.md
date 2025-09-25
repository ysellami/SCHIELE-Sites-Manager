# Station FollowUp Django - v2.0

## Description
Système de gestion et suivi des stations de dessalement et déminéralisation pour Schiele Maroc.

## Fonctionnalités
- 🏗️ Gestion des sites (160+ stations)
- 📊 Import Excel avec validation
- 📈 Dashboard avec statistiques
- 👥 Gestion des utilisateurs et rôles
- 📋 Gestion des tâches (Kanban)
- 💰 Module financier

## Démarrage
```bash
# Démarrage automatique
./start_django.bat

# Ou manuellement
venv_new\Scripts\python.exe manage.py runserver
```

## URLs Principales
- Dashboard: http://127.0.0.1:8000/dashboard/
- Import Sites: http://127.0.0.1:8000/import-export/sites/import/create/
- Administration: http://127.0.0.1:8000/admin/

## Technologies
- Django 5.0.8
- Python 3.13
- openpyxl (import Excel)
- Tailwind CSS

## Module d'Import
Le module d'import permet d'importer des sites depuis Excel avec :
- Validation automatique
- Gestion des doublons
- Rapports d'erreurs détaillés
- Interface intuitive

Développé pour Schiele Maroc.

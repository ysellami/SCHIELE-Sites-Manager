# 🏗️ **SCHIELE SITE MANAGER v1.0**

[![Django](https://img.shields.io/badge/Django-5.0.8-green.svg)](https://djangoproject.com/)
[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Version](https://img.shields.io/badge/Version-1.0-red.svg)](https://github.com/ysellami/SCHIELE-SITE-MANAGER)

## 📋 Description

**SCHIELE SITE MANAGER** est une application web Django moderne et complète pour la gestion et le suivi des stations de dessalement et déminéralisation d'eau. Cette solution professionnelle offre une interface épurée et intuitive pour gérer tous les aspects des projets de traitement d'eau de Schiele Maroc.

## ✨ Fonctionnalités Principales

### 🏗️ **Gestion Complète des Sites**
- **Suivi en temps réel** des stations de dessalement et déminéralisation
- **Géolocalisation avancée** avec cartographie interactive Leaflet
- **Phases de projet détaillées** avec diagrammes de Gantt
- **Gestion budgétaire** et suivi des coûts en temps réel
- **Équipes et responsables** avec système de permissions

### 📋 **Système de Tâches Moderne**
- **Vue Kanban** avec drag & drop fluide
- **Dashboard interactif** avec statistiques en temps réel
- **Système de priorités** et gestion des échéances
- **Assignation d'équipe** et collaboration
- **Notifications automatiques** et rappels

### 💰 **Module Financier Avancé**
- **Budgets prévisionnels** et suivi des dépenses
- **Système de facturation** intégré
- **Rapports financiers** avec graphiques
- **Analyse des coûts** par projet et région
- **Indicateurs de performance** financière

### 📊 **Analytics & Business Intelligence**
- **Dashboard exécutif** avec KPIs temps réel
- **Graphiques interactifs** Chart.js
- **Rapports personnalisables** PDF/Excel
- **Statistiques avancées** par région/type
- **Tendances et prévisions**

### 🗺️ **Cartographie Interactive**
- **Carte Leaflet** avec clustering intelligent
- **Filtres dynamiques** par région, type, statut
- **Statistiques géographiques** en temps réel
- **Export KML/GeoJSON** pour SIG
- **Vue satellite** et couches personnalisées

### 📄 **Gestion Documentaire**
- **Centralisation** des documents projet
- **Système de versioning** automatique
- **Catégorisation intelligente** par type
- **Recherche full-text** avancée
- **Workflow de validation** documentaire

## 🛠️ Stack Technologique

### **Backend Robuste**
- **Django 5.0.8** - Framework web Python moderne
- **SQLite/PostgreSQL** - Base de données relationnelle
- **Django REST Framework** - API REST complète
- **Celery + Redis** - Tâches asynchrones
- **Django Extensions** - Outils de développement

### **Frontend Moderne**
- **HTML5/CSS3** - Standards web modernes
- **JavaScript ES6+** - Interactivité avancée
- **Tailwind CSS** - Framework CSS utilitaire
- **HTMX** - Interactions dynamiques sans SPA
- **Chart.js** - Visualisations de données
- **Font Awesome** - Iconographie professionnelle

### **Cartographie & Géolocalisation**
- **Leaflet** - Cartes interactives légères
- **OpenStreetMap** - Données cartographiques libres
- **GeoJSON** - Format standard géographique
- **Clustering** - Optimisation affichage marqueurs

### **Outils de Développement**
- **Django Debug Toolbar** - Débogage avancé
- **Django Extensions** - Commandes utilitaires
- **CORS Headers** - Gestion CORS
- **Widget Tweaks** - Personnalisation formulaires

## 🚀 Installation Rapide

### Prérequis
- Python 3.8+
- pip (gestionnaire de paquets Python)

### Étapes d'installation

1. **Cloner le repository**
```bash
git clone <repository-url>
cd schiele-maroc-stations-followup
```

2. **Créer l'environnement virtuel**
```bash
python -m venv venv
venv\Scripts\activate  # Windows
# ou
source venv/bin/activate  # Linux/Mac
```

3. **Installer les dépendances**
```bash
pip install -r requirements.txt
```

4. **Configurer la base de données**
```bash
python manage.py migrate
```

5. **Lancer l'application**
```bash
python manage.py runserver
```

6. **Accéder à l'application**
Ouvrez votre navigateur sur : http://127.0.0.1:8000/

## 🔐 Comptes de Démonstration

| Rôle | Email | Mot de passe | Permissions |
|------|-------|--------------|-------------|
| **Administrateur** | `admin@schiele.ma` | `admin123` | Accès complet |
| **Manager** | `manager@schiele.ma` | `manager123` | Gestion projets |
| **Superviseur** | `superviseur@schiele.ma` | `superviseur123` | Supervision |
| **Technicien** | `technicien@schiele.ma` | `technicien123` | Exécution |

## 📁 Architecture du Projet

```
schiele-maroc-stations-followup/
├── 🏗️ sites/              # Gestion des stations
├── 📋 tasks/              # Gestion des tâches
├── 💰 finance/            # Gestion financière
├── 📄 docs/               # Gestion documentaire
├── 📊 analytics/          # Analytics et KPI
├── 🗺️ maps/               # Cartographie
├── 🔔 notifications/      # Notifications
├── 📈 reports/            # Rapports
├── 👥 users/              # Gestion utilisateurs
├── 📤 import_export/      # Import/Export Excel
├── 🎨 templates/          # Templates HTML
├── 📦 static/             # Assets (CSS, JS, images)
└── 📁 media/              # Fichiers uploadés
```

## 🎨 Interface Utilisateur

### Design System
- **Style** : Moderne avec glassmorphism et dégradés
- **Couleurs** : Palette cohérente par module
- **Typography** : Hiérarchie claire et lisible
- **Responsive** : Mobile-first, compatible tous écrans

### Fonctionnalités UX
- **Navigation intuitive** avec breadcrumbs
- **Recherche avancée** avec filtres multiples
- **Pagination optimisée** (50 éléments/page)
- **Actions en lot** pour l'efficacité
- **Feedback visuel** immédiat

## 📊 Données et KPI

L'application contient **410 enregistrements** de démonstration :
- **160 sites** réels importés depuis Excel
- **150 tâches** avec assignations et priorités
- **100 factures** avec montants et échéances

### KPI Disponibles
- **Sites** : Total, par type, par statut, par région
- **Tâches** : Total, par statut, par priorité, critiques
- **Finance** : Total factures, montants, statuts paiement
- **Documents** : Total, par type, par statut validation

## 🔧 Configuration Avancée

### Variables d'environnement
```env
# Production
DEBUG=False
SECRET_KEY=your-super-secret-key
ALLOWED_HOSTS=your-domain.com

# Base de données
DATABASE_URL=postgresql://user:pass@localhost/dbname

# Schiele Maroc
COMPANY_NAME=Schiele Maroc
APP_NAME=Schiele Maroc Stations FollowUp
```

### Personnalisation
- **Logo** : Remplacer `static/images/schiele-logo.svg`
- **Couleurs** : Modifier les variables CSS dans les templates
- **Modules** : Activer/désactiver dans `INSTALLED_APPS`

## 📈 Utilisation

### Workflow Recommandé
1. **Connexion** avec un compte approprié
2. **Gestion des sites** : Ajouter/modifier les stations
3. **Planification** : Créer et assigner les tâches
4. **Suivi** : Utiliser les tableaux de bord KPI
5. **Documentation** : Uploader et organiser les fichiers
6. **Rapports** : Générer les analyses périodiques

### Bonnes Pratiques
- **Rôles** : Respecter les permissions par rôle
- **Données** : Maintenir la cohérence des informations
- **Documents** : Utiliser le versioning pour les fichiers
- **Tâches** : Définir des échéances réalistes

## 🤝 Support et Maintenance

### Support Technique
- **Documentation** : Consultez le cahier des charges complet
- **Logs** : Vérifiez les logs Django pour le debugging
- **Performance** : Surveillez les requêtes base de données

### Maintenance
- **Sauvegardes** : Planifier des sauvegardes régulières
- **Mises à jour** : Suivre les mises à jour de sécurité Django
- **Monitoring** : Surveiller les performances en production

## 📝 Licence

Ce projet est développé pour **Schiele Maroc**. Tous droits réservés.

---

## 🏆 Développé avec Excellence

**Schiele Maroc Stations FollowUp** - Solution moderne et complète pour la gestion des projets de traitement d'eau.

*© 2025 Schiele Maroc - Tous droits réservés*

# CAHIER DES CHARGES - STATIONS DE DESSALEMENT ONEE

**Version :** 1.0  
**Date :** Septembre 2025  
**Projet :** Système de Gestion Intégré des Stations de Dessalement  
**Client :** Office National de l'Électricité et de l'Eau potable (ONEE)  

---

## CONTEXTE

### Enjeux Opérationnels
- **160+ sites** de dessalement et déminéralisation actifs
- **12 régions administratives** avec spécificités géographiques
- **Capacités variables :** De 3 L/s (stations rurales) à 3 500 L/s (Casablanca)
- **Statuts multiples :** 15% en préparation, 35% en exécution, 25% en service, 25% livrés

### Objectifs Business
- **Réduction délais de traitement :** 60% (de 5 jours à 2 jours)
- **Optimisation des coûts :** 15% d'économies sur frais de gestion
- **Amélioration qualité service :** Satisfaction clients >95%
- **Accélération prise de décision :** Temps de réponse <24h pour décisions critiques

---

## UTILISATEURS CIBLES

### Manager (Directeur Régional)
- **Profil :** Yousef SELLAMI Benali, 48 ans, supervision 160 sites
- **Besoins :** Vision stratégique, mobilité, alertes critiques

### Superviseur (Chef de Projet)
- **Profil :** SAAD OUADDI, 35 ans, gestion 80 projets
- **Besoins :** Suivi détaillé, gestion d'équipe, coordination

### Technicien (Ingénieur de Terrain)
- **Profil :** HICHAM GRARI, 45 ans, suivi technique 50 sites
- **Besoins :** Saisie mobile, simplicité, mode offline

---

## MODULES FONCTIONNELS

### 1. Authentification et Gestion des Utilisateurs

#### Système d'Authentification
- **Authentification primaire :** Email/mot de passe avec politique sécurité
- **2FA :** SMS, email ou application authenticator
- **SSO :** Intégration Active Directory

#### Matrice des Permissions

| Fonctionnalité | Manager | Superviseur | Technicien | Viewer |
|----------------|---------|-------------|------------|--------|
| Gestion Sites | CRUD | CRU | R | R |
| Gestion Tâches | CRUD | CRUD | CRU | R |
| Gestion Financière | CRUD | CRUD | CRU | R |
| Export Données | ✓ | ✓ | Limité | - |

### 2. Tableau de Bord Central

#### KPIs Stratégiques
**Indicateurs Opérationnels :**
- Total Sites : 163 sites actifs
- Sites en Cours : 57 sites (35%)
- Avancement Moyen : 67% (objectif 70%)
- Sites en Retard : 12 sites (7%)
- Sites mise en service
- Sites Mis en Eau
- Sites réceptionnés
- Sites bloqués
- Sites manquants de ressources en Eau

**Indicateurs Financiers :**
- Budget Total : 900 000 000 MAD
- Taux Facturation
- Taux Encaissement
- Écart Budgétaire

### 3. Gestion des Sites

#### CRUD Sites Complet
- **Création :** Formulaire validation temps réel
- **Consultation :** Liste paginée, filtres avancés
- **Modification :** Workflow validation, traçabilité
- **Suppression :** Logique avec archivage
- **Affichage carte :** Sites avec données géographiques, statut et avancement

#### Données Site Complètes
- **Identification :** libellé, code, type
- **Technique :** capacité, technologie
- **Localisation :** région, coordonnées GPS
- **Financier :** budget, facturation
- **Planning :** dates contractuelles, avancement, délais de livraison, délais consommés, arrêts et reprises
- **Acteurs :** maître d'œuvre, entreprises, responsable du site

### 4. Gestion des Tâches Kanban

#### Interface Kanban
- **Colonnes :** Backlog, À faire, En cours, En révision, Terminé
- **Drag & drop :** Mise à jour automatique statut
- **Filtres :** Par assigné, priorité, échéance, site, région, province, chef de projet
- **WIP Limits :** Limitation travail en cours
- **Alertes et rappels :** rappel des tâches en cours avec rappel automatique par mail, tâches en retard

#### Gestion Tâches Enrichie
- Création avec titre, description, priorité
- Assignation intelligente avec suggestions
- Notifications multi-canaux avec escalade
- Suivi temps et avancement détaillé

### 5. Suivi Financier

#### Contrôle Budgétaire
- Suivi temps réel budget vs réalisé
- Alertes automatiques dépassements >5%
- Projections scénarios optimiste/pessimiste
- Génération factures avec quantités facturées par mois, facturation mensuelle à saisir
- Workflow validation factures

#### Indicateurs Financiers
- **Taux facturation :** Objectif 92%
- **Délai encaissement :** Objectif <45 jours
- **Écart budgétaire :** Tolérance 3%
- **Cash-flow :** Prévisions 12 mois
- **Planning de facturation :** automatique depuis le planning (90% à facturer après la mise en eau et le reliquat après la réception provisoire) - paramètres configurables

### 6. Rapports et Analytics

#### Types de Rapports
1. **Synthèse Exécutive :** KPIs consolidés direction
2. **Avancement Détaillé :** État par site avec photos
3. **Financier Consolidé :** Situation budgétaire complète
4. **Risques et Conformité :** Sites à risque avec scoring

#### Génération Automatisée
- Planification quotidienne, hebdomadaire, mensuelle
- Formats PDF, Excel, CSV
- Distribution email automatique
- Personnalisation templates configurables

### 7. Cartographie Interactive

#### Visualisation Géographique
- Marqueurs colorés par statut avancement
- Taille proportionnelle à la capacité
- Clustering zones denses
- Tooltips informations temps réel
- Possibilité d'exporter les données vers Google Earth

#### Analytics Géographiques
- Statistiques régionales répartition par statut
- Zones d'influence modélisation hydraulique
- Optimisation recommandations implantation

### 8. Import/Export

#### Import Sécurisé
- Templates standardisés validation intégrée
- Mode simulation test avant import définitif
- Mapping intelligent colonnes automatiques
- Template Excel à définir selon les spécifications
- Gestion erreurs rapport détaillé

#### Export Flexible
- Sélection granulaire champs personnalisés
- Formats multiples Excel, CSV, JSON
- Compression gros volumes
- Traçabilité automatique

---

## ARCHITECTURE TECHNIQUE

### Stack Technologique Actuel
- **Backend :** Django 5.0.8 + Python 3.13
- **Frontend :** HTML/CSS/JavaScript + Bootstrap
- **Base de données :** SQLite
- **Authentification :** Django Auth + Custom User Model
- **APIs :** Django REST Framework

### Modèle de Données Principal

#### Entités Principales
- **Sites :** Stations de dessalement/déminéralisation
- **Tâches :** Actions à réaliser sur les sites
- **Utilisateurs :** Gestion des accès et permissions
- **Documents :** Fichiers attachés aux sites/tâches
- **Finances :** Budgets, factures, paiements

#### Statuts Sites
- Non lancé, En préparation, En exécution
- Mise en service, Mise en eau, Livré, Réceptionné, Bloqué

#### Données Site
- **Identification :** code, libellé, type de traitement
- **Technique :** capacité (L/s), technologie
- **Localisation :** région, province, coordonnées GPS
- **Financier :** budget, montants facturés/payés
- **Planning :** dates contractuelles/effectives, avancement

---

## EXIGENCES TECHNIQUES

### Performance
- **Page d'accueil :** <2 secondes
- **Recherche sites :** <3 secondes
- **Génération rapports :** <10 secondes
- **Utilisateurs simultanés :** 30 utilisateurs
- **Nombre de sites :** 500 sites maximum

### Sécurité
- Authentification Django + 2FA
- Autorisation basée sur les rôles (RBAC)
- HTTPS/TLS pour transport
- Logs détaillés et traçabilité

---

## ÉTAT ACTUEL DU PROJET

### Applications Django Existantes
- **users/** - Gestion des utilisateurs et authentification
- **sites/** - Gestion des sites de dessalement
- **tasks/** - Gestion des tâches (Kanban fonctionnel)
- **finance/** - Suivi financier
- **reports/** - Génération de rapports
- **maps/** - Cartographie interactive
- **analytics/** - Tableaux de bord et KPIs
- **notifications/** - Système de notifications
- **import_export/** - Import/export de données
- **docs/** - Gestion documentaire

### Fonctionnalités Opérationnelles
✅ **Authentification** - Système complet avec permissions  
✅ **Gestion Sites** - CRUD complet avec 160 sites en base  
✅ **Tableau Kanban** - Interface drag & drop fonctionnelle  
✅ **Tableaux de bord** - KPIs et analytics de base  
✅ **Base de données** - SQLite avec migrations appliquées  
✅ **Interface utilisateur** - Templates Bootstrap responsive  

### Prochaines Étapes
- Amélioration de l'interface utilisateur
- Intégration cartographie avancée
- Système de notifications en temps réel
- Rapports automatisés
- Module financier complet

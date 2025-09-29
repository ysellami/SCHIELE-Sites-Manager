# CAHIER DES CHARGES COMPLET
## TABLEAU DE BORD DE GESTION DES STATIONS DE DESSALEMENT - ONEE

**Version :** 1.0  
**Date :** Septembre 2025  
**Projet :** Système de Gestion Intégré des Stations de Dessalement  
**Client :** Office National de l'Électricité et de l'Eau potable (ONEE)  

---

## TABLE DES MATIÈRES

1. [PRÉSENTATION GÉNÉRALE](#1-présentation-générale)
2. [ANALYSE DU BESOIN](#2-analyse-du-besoin)
3. [SPÉCIFICATIONS FONCTIONNELLES](#3-spécifications-fonctionnelles)
4. [ARCHITECTURE TECHNIQUE](#4-architecture-technique)
5. [DESIGN ET EXPÉRIENCE UTILISATEUR](#5-design-et-expérience-utilisateur)
6. [EXIGENCES NON-FONCTIONNELLES](#6-exigences-non-fonctionnelles)
7. [SÉCURITÉ ET CONFORMITÉ](#7-sécurité-et-conformité)
8. [PLANNING ET MÉTHODOLOGIE](#8-planning-et-méthodologie)
9. [DÉPLOIEMENT ET MAINTENANCE](#9-déploiement-et-maintenance)
10. [ANNEXES TECHNIQUES](#10-annexes-techniques)

---

## 1. PRÉSENTATION GÉNÉRALE

### 1.1 Contexte Stratégique National

#### 1.1.1 L'ONEE et sa Mission

L'Office National de l'Électricité et de l'Eau potable (ONEE) est l'établissement public marocain de référence créé en 2012 par la fusion de l'ONE et de l'ONEP. Avec plus de 20 000 employés et un chiffre d'affaires de 25 milliards MAD, l'ONEE assure :

- **Production électrique :** 38% de la production nationale (18 000 MW installés)
- **Distribution d'eau potable :** Desserte de 98% de la population urbaine et 95% rurale
- **Infrastructures stratégiques :** Gestion de 145 barrages et 320 stations de pompage
- **Innovation énergétique :** Leader africain en énergies renouvelables (42% du mix énergétique)



### 1.2 Enjeux et Défis Opérationnels

#### 1.2.1 Complexité de la Gestion Multi-Sites
- **160+ sites** de dessalement et déminéralisation actifs
- **12 régions administratives** avec spécificités géographiques
- **Capacités variables :** De 3 L/s (stations rurales) à 3 500 L/s (Casablanca)
- **Statuts multiples :** 15% en préparation, 35% en exécution, 25% en service, 25% livrés

### 1.3 Objectifs Stratégiques du Projet

#### 1.3.1 Objectifs Business
- **Réduction délais de traitement :** 60% (de 5 jours à 2 jours)
- **Optimisation des coûts :** 15% d'économies sur frais de gestion
- **Amélioration qualité service :** Satisfaction clients >95%
- **Accélération prise de décision :** Temps de réponse <24h pour décisions critiques

#### 1.3.2 Retour sur Investissement
**Investissement initial :** 4,3 millions MAD  
**Bénéfices 3 ans :** 15,6 millions MAD  
**ROI :** 263% sur 3 ans, break-even à 14 mois

---

## 2. ANALYSE DU BESOIN

### 2.1 Personas et Cas d'Usage

#### 2.1.1 Manager (Directeur Régional)
- **Profil :** Yousef SELLAMI Benali, 48 ans, supervision 160 sites
- **Besoins :** Vision stratégique, mobilité, alertes critiques
- **Cas d'usage :** Revue matinale, réunion direction, gestion de crise

#### 2.1.2 Superviseur (Chef de Projet)
- **Profil :** SAAD OUADDI, 35 ans, gestion 80 projets
- **Besoins :** Suivi détaillé, gestion d'équipe, coordination
- **Cas d'usage :** Planification hebdomadaire, suivi quotidien

#### 2.1.3 Technicien (Ingénieur de Terrain)
- **Profil :** HICHAM GRARI, 45 ans, suivi technique 50 sites
- **Besoins :** Saisie mobile, simplicité, mode offline
- **Cas d'usage :** Saisie avancement, gestion non-conformités

---

## 3. SPÉCIFICATIONS FONCTIONNELLES

### 3.1 Module 1 : Authentification et Gestion des Utilisateurs

#### 3.1.1 Système d'Authentification
- **Authentification primaire :** Email/mot de passe avec politique sécurité
- **2FA :** SMS, email ou application authenticator
- **SSO :** Intégration Active Directory
- **Biométrie :** Empreinte digitale sur mobile ou FaceID

#### 3.1.2 Matrice des Permissions

| Fonctionnalité | Manager | Superviseur | Technicien | Viewer |
|----------------|---------|-------------|------------|--------|
| Gestion Sites | CRUD | CRU | R | R |
| Gestion Tâches | CRUD | CRUD | CRU | R |
| Gestion Financière | CRUD | CRUD | CRU | R |
| Gestion Documentaire | CRUD | CRUD | CRU | R |
| Configuration Système | CRUD | - | - | - |
| Export Données | ✓ | ✓ | Limité | - |

### 3.2 Module 2 : Tableau de Bord Central

#### 3.2.1 KPIs Stratégiques
**Indicateurs Opérationnels :**
- Total Sites : Calculé automatiquement depuis la base de données
- Sites en Cours : Calculé automatiquement (sites en exécution + mise en service + mise en eau)
- Avancement Moyen : Calculé automatiquement depuis le champ avancement des sites
- Sites en Retard : Calculé automatiquement (sites dépassant la date contractuelle)
- Sites Opérationnels : Calculé automatiquement (sites livrés + réceptionnés)
- Sites Mise en Service : Calculé automatiquement depuis le statut
- Sites Mis en Eau : Calculé automatiquement depuis le statut
- sites réceptionné
- sites BLoquées
- sites manquants de ressrouces en Eau

**Indicateurs Financiers :**
- Budget Total : 900000000 MAD
- Taux Facturation : 
- Taux Encaissement : 
- Écart Budgétaire : 

### 3.3 Module 3 : Gestion des Sites

#### 3.3.1 CRUD Sites Complet
- **Création :** Formulaire validation temps réel
- **Consultation :** Liste paginée, filtres avancés
- **Modification :** Workflow validation, traçabilité
- **Suppression :** Logique avec archivage
- **affichage dans une carte** : les sites ont des données geographique qui permet de les afficher sur une carte avec leu statut et avancement

#### 3.3.2 Données Site Complètes
- Identification (libellé, code, type)
- Technique (capacité, technologie)
- Localisation (région, coordonnées GPS)
- Financier (budget, facturation)
- Planning (dates contractuelles, avancement, délais de livraison, délai consommés, arrêts et reprises)
- Acteurs (maître d'œuvre, entreprises, responsable du site)

### 3.4 Module 4 : Gestion des Tâches Kanban

#### 3.4.1 Interface Kanban
- **Colonnes :** Backlog, À faire, En cours, En révision, Terminé
- **Drag & drop :** Mise à jour automatique statut
- **Filtres :** Par assigné, priorité, échéance, site, région, province, chef de projet
- **WIP Limits :** Limitation travail en cours
- **alertes et rappels** : rappel des tâches en cours avec un rappel automatique par mail, taches en retard, etc

#### 3.4.2 Gestion Tâches Enrichie
- Création avec titre, description, priorité
- Assignation intelligente avec suggestions
- Notifications multi-canaux avec escalade
- Suivi temps et avancement détaillé

### 3.5 Module 5 : Suivi Financier

#### 3.5.1 Contrôle Budgétaire
- Suivi temps réel budget vs réalisé
- Alertes automatiques dépassements >5%
- Projections scenarios optimiste/pessimiste
- génération factures sur système avec les quantités facturées par mois, facturation mensuelle à saisir
- Workflow validation factures

#### 3.5.2 Indicateurs Financiers
- Taux facturation : Objectif 92%
- Délai encaissement : Objectif <45 jours
- Écart budgétaire : Tolérance 3%
- Cash-flow : Prévisions 12 mois
- planning de facturation : automatique depuis le planning (90% à facturer après la mise en eau et le reliquat après la réception provisoire): ces termes à paramètrer dans le menu paramètrage facturation

### 3.6 Module 6 : Rapports et Analytics

#### 3.6.1 Types de Rapports
1. **Synthèse Exécutive :** KPIs consolidés direction
2. **Avancement Détaillé :** État par site avec photos
3. **Financier Consolidé :** Situation budgétaire complète
4. **Risques et Conformité :** Sites à risque avec scoring

#### 3.6.2 Génération Automatisée
- Planification quotidienne, hebdomadaire, mensuelle
- Formats PDF, Excel, CSV
- Distribution email automatique
- Personnalisation templates configurables

### 3.7 Module 7 : Cartographie Interactive

#### 3.7.1 Visualisation Géographique
- Marqueurs colorés par statut avancement
- Taille proportionnelle à la capacité
- Clustering zones denses
- Tooltips informations temps réel
- possibilité d'exporter les données vers google earth

#### 3.7.2 Analytics Géographiques
- Statistiques régionales répartition par statut
- Zones d'influence modélisation hydraulique
- Optimisation recommandations implantation

### 3.8 Module 8 : Import/Export

#### 3.8.1 Import Sécurisé
- Templates standardisés validation intégrée
- Mode simulation test avant import définitif
- Mapping intelligent colonnes automatiques : template excel à figer (proposition à faire selon les informations dans ce cahier des charges)
- Gestion erreurs rapport détaillé

#### 3.8.2 Export Flexible
- Sélection granulaire champs personnalisés
- Formats multiples Excel, CSV, JSON
- Compression gros volumes
- Traçabilité watermarking automatique

---

## 4. ARCHITECTURE TECHNIQUE

### 4.1 Architecture Globale

#### 4.1.1 Architecture 3-Tiers Moderne
```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   PRÉSENTATION  │    │     LOGIQUE     │    │    DONNÉES      │
│                 │    │                 │    │                 │
│ React 18 + TS   │◄──►│ Node.js + Express│◄──►│ SQLite + Redis  │
│ Tailwind CSS    │    │ API REST        │    │ File Storage    │
│ PWA Mobile      │    │ WebSocket       │    │ Backup S3       │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

#### 4.1.2 Stack Technologique

**Frontend :**
- React 18 avec Concurrent Features et Suspense
- TypeScript 5.0 pour type safety
- Tailwind CSS 3.0 avec design system personnalisé
- Vite pour build ultra-rapide
- React Query pour gestion état serveur

**Backend :**
- Node.js 18+ avec support ESM
- Express.js 4.18 avec middleware sécurisés
- TypeScript pour cohérence fullstack
- Prisma ORM pour type-safe database
- JWT + Refresh Tokens pour auth

**Base de Données :**
- SQLite avec WAL mode pour performance
- Redis pour cache et sessions
- Minio pour stockage fichiers

### 4.2 Base de Données

#### 4.2.1 Schéma Principal

**Table Sites :**
```sql
CREATE TABLE sites (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    code_site TEXT UNIQUE NOT NULL,
    libelle TEXT NOT NULL CHECK(length(libelle) >= 5),
    type_traitement TEXT CHECK(type_traitement IN ('Dessalement', 'Déminéralisation')) NOT NULL,
    capacite_lps REAL NOT NULL CHECK(capacite_lps > 0),
    
    -- Localisation
    region TEXT NOT NULL,
    province TEXT NOT NULL,
    commune TEXT,
    latitude REAL CHECK(latitude BETWEEN -90 AND 90),
    longitude REAL CHECK(longitude BETWEEN -180 AND 180),
    
    -- Statut et avancement
    statut TEXT CHECK(statut IN ('non lanceé','En préparation', 'En exécution', 'Mise en service', 'mise en eau','Livré', 'Réceptionné','Bloqué')) NOT NULL DEFAULT 'En préparation',
    avancement INTEGER DEFAULT 0 CHECK(avancement BETWEEN 0 AND 100),
    
    -- Financier
    budget_previsionnel REAL CHECK(budget_previsionnel >= 0),
    montant_facture REAL DEFAULT 0 CHECK(montant_facture >= 0),
    montant_paye REAL DEFAULT 0 CHECK(montant_paye >= 0),
    
    -- Planning
    date_debut_contractuelle DATE NOT NULL,
    date_fin_contractuelle DATE NOT NULL,
    date_debut_effective DATE,
    date_fin_effective DATE,
    
    -- Audit
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    created_by TEXT REFERENCES users(id),
    updated_by TEXT REFERENCES users(id),
    
    -- Contraintes
    CHECK(date_fin_contractuelle > date_debut_contractuelle),
    CHECK(montant_paye <= montant_facture)
);

Table pour les utilisateurs
table pour la gestion des documents
Table pour la gestion des tachee
table pour la planification des factures
table pour la gestion des paiements
table pour la planification des interventions
```

### 4.3 API REST

#### 4.3.1 Endpoints Sites
- GET /api/sites - Liste des sites avec pagination
- POST /api/sites - Création site
- PUT /api/sites/:id - Mise à jour site
- DELETE /api/sites/:id - Suppression site

#### 4.3.2 Endpoints Tasks
- GET /api/tasks - Liste des tâches
- POST /api/tasks - Création tâche
- PUT /api/tasks/:id - Mise à jour tâche
- PATCH /api/tasks/:id/status - Changement statut

#### 4.3.3 Endpoints Analytics
- GET /api/analytics/dashboard - KPIs tableau de bord
- GET /api/analytics/financial - Indicateurs financiers
- GET /api/analytics/regional - Statistiques régionales

---

## 5. DESIGN ET EXPÉRIENCE UTILISATEUR

### 5.1 Design System 

#### 5.1.1 Charte Graphique
- **Couleurs primaires :** Bleu ONEE #1E40AF, #3B82F6
- **Couleurs fonctionnelles :** Success #10B981, Warning #F59E0B, Error #EF4444
- **Typographie :** Inter, système fonts
- **Espacements :** Scale 4pt (4px, 8px, 16px, 24px, 32px)

#### 5.1.2 Composants UI Standards
- Boutons avec variants primary, secondary, outline
- Cards standardisées avec title, content, actions
- Inputs avec validation et messages d'erreur
- Tables avec tri, pagination, filtres

### 5.2 Responsive Design

#### 5.2.1 Breakpoints
- Mobile : 320px - 767px
- Tablet : 768px - 1023px
- Desktop : 1024px - 1279px
- Large Desktop : 1280px+

#### 5.2.2 Navigation Adaptative
- Menu hamburger sur mobile
- Sidebar fixe sur desktop
- Breadcrumbs pour navigation
- Tabs pour organisation contenu

---

## 6. EXIGENCES NON-FONCTIONNELLES

### 6.1 Performance

#### 6.1.1 Temps de Réponse
- **Page d'accueil :** <2 secondes
- **Recherche sites :** <3 secondes
- **Génération rapports :** <10 secondes
- **Export données :** <30 secondes

#### 6.1.2 Scalabilité
- **Utilisateurs simultanés :** 30 utilisateurs
- **Nombre de sites :** 500 sites maximum
- **Tâches actives :** 10 000 tâches
- **Stockage :** 500 GB données + 100 GB fichiers

### 6.2 Disponibilité

#### 6.2.1 Objectifs SLA
- **Disponibilité :** 99.5% (43.8 heures d'arrêt/an)
- **Heures de service :** 24/7 avec maintenance programmée
- **Fenêtre maintenance :** Dimanche 02h00-06h00
- **Recovery Time Objective (RTO) :** 4 heures
- **Recovery Point Objective (RPO) :** 1 heure

### 6.3 Sécurité

#### 6.3.1 Authentification
- Politique mots de passe renforcée
- 2FA obligatoire pour rôles sensibles
- Session timeout 8 heures
- Verrouillage compte après 5 tentatives

#### 6.3.2 Chiffrement
- HTTPS/TLS 1.3 pour transport
- AES-256 pour données sensibles
- Hachage bcrypt pour mots de passe
---

## 7. SÉCURITÉ ET CONFORMITÉ

### 7.1 Sécurité des Données

#### 7.1.1 Classification des Données
- **Public :** Informations générales sites
- **Interne :** Données opérationnelles
- **Confidentiel :** Données financières
- **Secret :** Données stratégiques

#### 7.1.2 Contrôles d'Accès
- Authentification multi-facteurs
- Autorisation basée sur les rôles (RBAC)
- Principe du moindre privilège
- Révision périodique des accès

### 7.2 Conformité Réglementaire

#### 7.2.1 Audit et Traçabilité
- Logs détaillés toutes actions
- Retention logs 7 ans
- Audit trails immutables
- Rapports conformité automatiques

---

## 8. PLANNING ET MÉTHODOLOGIE

### 8.1 Méthodologie Agile

#### 8.1.1 Framework Scrum
- **Sprints :** 2 semaines
- **Équipe :** 1 PO, 1 SM, 4-6 développeurs
- **Cérémonies :** Planning, Daily, Review, Retrospective
- **Artefacts :** Product Backlog, Sprint Backlog, Increment

#### 8.1.2 Phases de Développement

**Phase 1 : Foundation (Sprints 1-3) - 6 semaines**
- Setup infrastructure et environnements
- Architecture de base et authentification
- Gestion utilisateurs et permissions
- Tableau de bord basique

**Phase 2 : Core Features (Sprints 4-8) - 10 semaines**
- Gestion complète des sites
- Système de tâches Kanban
- Suivi financier de base
- Notifications et alertes

**Phase 3 : Advanced Features (Sprints 9-12) - 8 semaines**
- Rapports et analytics avancés
- Cartographie interactive
- Import/export données
- Optimisations performance

**Phase 4 : Polish & Deploy (Sprints 13-15) - 6 semaines**
- Tests utilisateurs et corrections
- Documentation complète
- Formation utilisateurs
- Déploiement production


---

## 9. DÉPLOIEMENT ET MAINTENANCE

### 9.1 Stratégie de Déploiement

#### 9.1.1 Environnements
- **Développement :** Intégration continue
- **Test :** Validation fonctionnelle
- **Pré-production :** Tests utilisateurs
- **Production :** Environnement live

#### 9.1.2 Processus de Déploiement
- CI/CD avec GitLab/GitHub Actions
- Tests automatisés obligatoires
- Déploiement blue-green
- Rollback automatique si échec


---

## 10. ANNEXES TECHNIQUES

### 10.1 Dictionnaire de Données

#### 10.1.1 Entités Principales
- **Site :** Station de dessalement ou déminéralisation
- **Tâche :** Action à réaliser sur un site
- **Document :** Fichier attaché à un site ou une tâche- **Utilisateur :** Personne ayant accès au système
- **Rapport :** Document généré automatiquement

#### 10.1.2 Attributs Détaillés
Voir schémas de base de données section 4.2 pour définitions complètes des champs et contraintes.

### 10.2 Spécifications API Complètes

#### 10.2.1 Format des Réponses
```json
{
  "success": true,
  "data": {},
  "pagination": {
    "page": 1,
    "limit": 20,
    "total": "{{ total_sites }}",
    "totalPages": 9
  },
  "meta": {
    "timestamp": "2025-09-07T14:30:00Z",
    "version": "1.0.0"
  }
}
```

#### 10.2.2 Codes d'Erreur
- **200 :** Succès
- **400 :** Erreur validation
- **401 :** Non authentifié
- **403 :** Non autorisé
- **404 :** Ressource non trouvée
- **500 :** Erreur serveur

### 10.3 Guide d'Installation





#### 10.3.3 Installation Frontend
```bash
# Build application
npm run build

# Serveur web (nginx)
sudo apt-get install nginx
sudo cp nginx.conf /etc/nginx/sites-available/dashboard
sudo ln -s /etc/nginx/sites-available/dashboard /etc/nginx/sites-enabled/
sudo systemctl reload nginx
```

### 10.4 Procédures de Sauvegarde

#### 10.4.1 Sauvegarde Base de Données
```bash
#!/bin/bash
# Script sauvegarde quotidienne
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/backups/database"
DB_FILE="/app/data/database.sqlite"

# Sauvegarde SQLite
sqlite3 $DB_FILE ".backup $BACKUP_DIR/backup_$DATE.sqlite"

# Compression
gzip $BACKUP_DIR/backup_$DATE.sqlite

# Nettoyage (garder 30 jours)
find $BACKUP_DIR -name "*.gz" -mtime +30 -delete
```

#### 10.4.2 Sauvegarde Fichiers
```bash
#!/bin/bash
# Sauvegarde fichiers uploadés
rsync -av --delete /app/uploads/ /backups/files/
aws s3 sync /backups/ s3://onee-dashboard-backups/
```


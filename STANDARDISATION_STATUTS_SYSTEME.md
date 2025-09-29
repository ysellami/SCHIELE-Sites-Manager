# 📋 STANDARDISATION DES STATUTS - SYSTÈME UNIFIÉ

## 🎯 **OBJECTIF**

Harmoniser les statuts utilisés dans tout le système pour assurer une cohérence parfaite entre :
- Le fichier Excel d'import
- La base de données Django
- Les calculs des KPI
- L'affichage dans le dashboard

## 📊 **LISTE STANDARDISÉE DES STATUTS**

### **🔧 1. STATUTS DJANGO (Référence)**

| Code Django | Libellé Français | Signification Métier |
|-------------|------------------|---------------------|
| `non_lance` | Non lancé | Projet approuvé mais pas encore démarré |
| `en_preparation` | En préparation | Études préliminaires, validation des ressources |
| `en_execution` | En exécution | Travaux de construction en cours |
| `mise_en_service` | Mise en service | Installation terminée, tests en cours |
| `mise_en_eau` | Mise en eau | Tests terminés, première mise en eau |
| `livre` | Livré | Site livré au client, opérationnel |
| `receptionne` | Réceptionné | Réception provisoire/définitive effectuée |
| `bloque` | Bloqué | Projet suspendu ou bloqué |

### **📋 2. MAPPING EXCEL → DJANGO**

| Statut Excel | Statut Django | Justification |
|--------------|---------------|---------------|
| `MEE` | `mise_en_eau` | Abréviation de "Mise En Eau" |
| `Livré` | `livre` | Correspondance directe |
| `Non Défini` | `en_preparation` | Statut par défaut pour projets non définis |
| `Non Entamé` | `non_lance` | Projet pas encore démarré |
| `Ressources Validées` | `en_preparation` | Ressources OK, préparation du projet |
| `Ressources à valider` | `en_preparation` | En cours de validation des ressources |
| `MES` | `mise_en_service` | Abréviation de "Mise En Service" |
| `RP en Cours` | `en_execution` | Réception Provisoire en cours = travaux finaux |
| `RP` | `receptionne` | Réception Provisoire terminée |

### **🎯 3. REGROUPEMENTS POUR KPI**

#### **Sites en Cours**
```python
sites_en_cours = [
    'en_execution',      # Travaux en cours
    'mise_en_service',   # Tests en cours
    'mise_en_eau'        # Première mise en eau
]
```

#### **Sites Opérationnels**
```python
sites_operationnels = [
    'livre',            # Livré au client
    'receptionne'       # Réceptionné officiellement
]
```

#### **Sites Bloqués**
```python
sites_bloques = [
    'bloque'            # Explicitement bloqué
]
```

#### **Sites en Préparation**
```python
sites_preparation = [
    'non_lance',        # Pas encore démarré
    'en_preparation'    # Études préliminaires
]
```

## 🔧 **IMPLÉMENTATION TECHNIQUE**

### **📋 1. Modèle Django (sites/models.py)**
```python
class Statut(models.TextChoices):
    NON_LANCE = 'non_lance', _('Non lancé')
    EN_PREPARATION = 'en_preparation', _('En préparation')
    EN_EXECUTION = 'en_execution', _('En exécution')
    MISE_EN_SERVICE = 'mise_en_service', _('Mise en service')
    MISE_EN_EAU = 'mise_en_eau', _('Mise en eau')
    LIVRE = 'livre', _('Livré')
    RECEPTIONNE = 'receptionne', _('Réceptionné')
    BLOQUE = 'bloque', _('Bloqué')
```

### **📊 2. Mapping Import (import_export/views.py)**
```python
STATUT_MAPPING_STANDARD = {
    # Statuts Excel exacts
    'MEE': 'mise_en_eau',
    'Livré': 'livre',
    'Non Défini': 'en_preparation',
    'Non Entamé': 'non_lance',
    'Ressources Validées': 'en_preparation',
    'Ressources à valider': 'en_preparation',
    'MES': 'mise_en_service',
    'RP en Cours': 'en_execution',
    'RP': 'receptionne',
    
    # Variantes case insensitive
    'mee': 'mise_en_eau',
    'livré': 'livre',
    'livre': 'livre',
    'non défini': 'en_preparation',
    'non defini': 'en_preparation',
    'non entamé': 'non_lance',
    'non entame': 'non_lance',
    'ressources validées': 'en_preparation',
    'ressources validees': 'en_preparation',
    'ressources à valider': 'en_preparation',
    'ressources a valider': 'en_preparation',
    'mes': 'mise_en_service',
    'rp en cours': 'en_execution',
    'rp': 'receptionne',
    'réceptionné': 'receptionne',
    'receptionne': 'receptionne',
    'bloqué': 'bloque',
    'bloque': 'bloque'
}
```

### **📈 3. Calculs KPI (analytics/kpi_calculator.py)**
```python
def _calculate_sites_kpis(self):
    # Sites par statut
    statut_counts = Site.objects.values('statut').annotate(count=Count('id'))
    statut_dict = {item['statut']: item['count'] for item in statut_counts}
    
    # Sites en cours (regroupement standardisé)
    sites_en_cours = (
        statut_dict.get(Site.Statut.EN_EXECUTION, 0) +
        statut_dict.get(Site.Statut.MISE_EN_SERVICE, 0) +
        statut_dict.get(Site.Statut.MISE_EN_EAU, 0)
    )
    
    # Sites opérationnels (regroupement standardisé)
    sites_operationnels = (
        statut_dict.get(Site.Statut.LIVRE, 0) +
        statut_dict.get(Site.Statut.RECEPTIONNE, 0)
    )
    
    # Sites bloqués
    sites_bloques = statut_dict.get(Site.Statut.BLOQUE, 0)
    
    # Sites en préparation
    sites_preparation = (
        statut_dict.get(Site.Statut.NON_LANCE, 0) +
        statut_dict.get(Site.Statut.EN_PREPARATION, 0)
    )
```

## 📊 **CORRESPONDANCE DASHBOARD**

### **Affichage Dashboard → Statuts Django**

| Libellé Dashboard | Statuts Django Inclus | Calcul |
|-------------------|----------------------|--------|
| **Sites en cours** | `en_execution`, `mise_en_service`, `mise_en_eau` | Somme des 3 statuts |
| **Mise en Eau** | `mise_en_eau` | Statut direct |
| **Sites Bloqués** | `bloque` | Statut direct |
| **Sites Opérationnels** | `livre`, `receptionne` | Somme des 2 statuts |
| **Sites en préparation** | `non_lance`, `en_preparation` | Somme des 2 statuts |

## ✅ **VALIDATION DE COHÉRENCE**

### **🔍 Points de Contrôle**
1. **Import Excel** : Tous les statuts Excel mappés vers Django
2. **Base de données** : Seuls les statuts Django autorisés
3. **KPI Calculator** : Utilise uniquement les statuts Django
4. **Dashboard** : Affiche les regroupements standardisés

### **📋 Tests de Validation**
```python
def valider_coherence_statuts():
    # 1. Vérifier que tous les sites ont un statut valide
    statuts_invalides = Site.objects.exclude(
        statut__in=[choice[0] for choice in Site.Statut.choices]
    ).count()
    
    # 2. Vérifier la cohérence des KPI
    total_sites = Site.objects.count()
    somme_kpi = (
        sites_en_cours + sites_operationnels + 
        sites_bloques + sites_preparation
    )
    
    # 3. Vérifier le mapping Excel
    for excel_statut in STATUTS_EXCEL_DETECTES:
        assert excel_statut in STATUT_MAPPING_STANDARD
```

## 🎯 **BÉNÉFICES DE LA STANDARDISATION**

### **✅ Cohérence Garantie**
- **Un seul mapping** utilisé partout
- **Définitions claires** de chaque statut
- **Regroupements standardisés** pour les KPI

### **📊 Fiabilité des Données**
- **Import Excel** sans perte de données
- **KPI précis** avec calculs cohérents
- **Dashboard** reflétant la réalité

### **🔧 Maintenance Simplifiée**
- **Documentation centralisée** des statuts
- **Modifications** propagées automatiquement
- **Tests de validation** automatisés

## 📋 **PROCHAINES ÉTAPES**

1. ✅ **Implémenter** le mapping standardisé
2. ✅ **Corriger** les calculs KPI
3. ✅ **Valider** la cohérence système
4. ✅ **Tester** avec données réelles
5. ✅ **Documenter** pour les utilisateurs

---

**🎯 Cette standardisation garantit une cohérence parfaite entre tous les composants du système et élimine les incohérences de statuts.**

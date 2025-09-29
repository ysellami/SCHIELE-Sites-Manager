
# DANS import_export/views.py - Fonction simple_excel_import
# Remplacer le header_mapping existant par celui-ci :

header_mapping = {
    # Mapping existant (à conserver)
    'Région': 'region',
    'code_station': 'code_station',
    'Province': 'province',
    'libelle': 'libelle',
    'Type_de_traitement': 'type_de_traitement',
    'Capacité_en_l/s': 'capacite_en_lps',
    'statut': 'statut',
    'Commentaires': 'commentaires',
    'latitude': 'latitude',
    'longitude': 'longitude',
    'Situation_forage': 'situation_forage',
    
    # NOUVEAU MAPPING DES DATES (à ajouter)
    'Date_d\'OS': 'date_dos',
    'Date_dernier_Forage': 'date_dernier_forage',
    'GC_Début': 'gc_debut',
    'GC_Fin': 'gc_fin',
    'Raccordement_EB_Début': 'raccordement_eb_debut',
    'Raccordement_EB_Fin': 'raccordement_eb_fin',
    'Hydraulique_interne_Début': 'hydraulique_interne_debut',
    'Hydraulique_interne_Fin': 'hydraulique_interne_fin',
    'Raccordement_ET_Début': 'raccordement_et_debut',
    'Raccordement_ET_Fin': 'raccordement_et_fin',
    'Rejet_Début': 'rejet_debut',
    'Rejet_Fin': 'rejet_fin',
    'Réception_devis_Raccord_Elec': 'reception_devis_raccord_elec',
    'Raccord_Elec_Début': 'raccord_elec_debut',
    'Raccord_Elec_Fin': 'raccord_elec_fin',
    'Raccord_Elec_Pose_Compteur': 'raccord_elec_pose_compteur',
    'Mise_En_Service_Début': 'mise_en_service_debut',
    'Mise_En_Service_Fin': 'mise_en_service_fin',
    'Mise_En_Eau': 'mise_en_eau',
    'Réception_provisoire': 'reception_provisoire',
    'PV_prévue': 'pv_prevue',
    'Date_de_Fin_Contractuelle': 'date_de_fin_contractuelle',
    'Date_de_fin_prévue': 'date_de_fin_prevue',
}

# NOUVEAU CODE POUR GÉRER LES DATES CONVERTIES EN BOOLÉENS
# Ajouter cette fonction avant la boucle d'import :

def convertir_date_en_boolean(valeur_date):
    """Convertit une date Excel en booléen (True si date existe)"""
    if pd.isna(valeur_date) or valeur_date == '' or valeur_date is None:
        return False
    return True

# DANS LA BOUCLE D'IMPORT, ajouter ce code pour les champs booléens :

# Gestion spéciale des dates converties en booléens
boolean_date_mapping = {
    'Essais_de_pompage': 'essais_de_pompage',
    'Analyse_de_la_qualité_d\'eau': 'analyse_de_la_qualite_deau',
    'Validation_définitive_du_site_par_la_CLS': 'validation_definitive_du_site_par_la_cls',
}

for col_excel, champ_db in boolean_date_mapping.items():
    if col_excel in row and hasattr(site, champ_db):
        valeur_boolean = convertir_date_en_boolean(row[col_excel])
        setattr(site, champ_db, valeur_boolean)

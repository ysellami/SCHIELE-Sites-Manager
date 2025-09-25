#!/usr/bin/env python
"""
Créer un fichier Excel de test pour l'import de sites
"""

import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill

def create_test_excel():
    """Créer un fichier Excel de test"""
    
    # Créer un nouveau classeur
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "template_import_sites"
    
    # En-têtes
    headers = [
        "Libellé",
        "Région", 
        "Province",
        "Type_de_traitement",
        "Capacité_en_l/s",
        "Chef_de_Projet",
        "Responsable_Travaux",
        "Commentaires"
    ]
    
    # Style pour les en-têtes
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    header_alignment = Alignment(horizontal="center", vertical="center")
    
    # Ajouter les en-têtes
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
    
    # Données de test
    test_data = [
        [
            "Station Dessalement Agadir",
            "Souss-Massa",
            "Agadir-Ida-Ou-Tanane",
            "Dessalement",
            "50.5",
            "Ahmed Benali",
            "Mohamed Alami",
            "Station principale pour la région d'Agadir"
        ],
        [
            "Station Déminéralisation Casablanca",
            "Casablanca-Settat",
            "Casablanca",
            "Déminéralisation",
            "75.2",
            "Fatima Zahra",
            "Hassan Tazi",
            "Station urbaine haute capacité"
        ],
        [
            "Station Dessalement Dakhla",
            "Dakhla-Oued Ed-Dahab",
            "Oued Ed-Dahab",
            "Dessalement",
            "25.0",
            "Omar Benjelloun",
            "Aicha Mansouri",
            "Station pour le développement du Sud"
        ],
        [
            "Station Déminéralisation Fès",
            "Fès-Meknès",
            "Fès",
            "Déminéralisation",
            "40.8",
            "Youssef Alaoui",
            "Nadia Berrada",
            "Station historique rénovée"
        ],
        [
            "Station Dessalement Tanger",
            "Tanger-Tétouan-Al Hoceima",
            "Tanger-Assilah",
            "Dessalement",
            "60.0",
            "Rachid Benkirane",
            "Laila Chraibi",
            "Station stratégique du Nord"
        ]
    ]
    
    # Ajouter les données
    for row_idx, row_data in enumerate(test_data, 2):
        for col_idx, value in enumerate(row_data, 1):
            ws.cell(row=row_idx, column=col_idx, value=value)
    
    # Ajuster la largeur des colonnes
    for col in ws.columns:
        max_length = 0
        column = col[0].column_letter
        for cell in col:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column].width = adjusted_width
    
    # Sauvegarder le fichier
    filename = "test_import_sites.xlsx"
    wb.save(filename)
    print(f"✅ Fichier Excel créé: {filename}")
    print(f"📊 Contient {len(test_data)} sites de test")
    
    return filename

if __name__ == '__main__':
    create_test_excel()

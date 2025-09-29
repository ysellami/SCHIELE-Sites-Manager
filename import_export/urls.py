from django.urls import path
from . import views

app_name = 'import_export'

urlpatterns = [
    # Dashboard Import/Export
    path('', views.import_export_dashboard, name='dashboard'),
    
    # Imports (ancien système supprimé - utiliser sites/import/ à la place)
    
    # Exports - Système unifié
    path('exports/', views.export_list, name='export_list'),
    path('exports/<int:pk>/', views.export_detail, name='export_detail'),
    path('exports/create/', views.create_export, name='create_export'),

    # Import Sites - Nouvelles URLs
    path('sites/import/', views.site_import_list, name='site_import_list'),
    path('sites/import/create/', views.site_import_create, name='site_import_create'),
    path('sites/clear-table/', views.site_clear_table, name='site_clear_table'),
    path('sites/import/<int:pk>/', views.site_import_detail, name='site_import_detail'),
    path('sites/import/<int:pk>/analyze/', views.site_import_analyze, name='site_import_analyze'),
    path('sites/import/<int:pk>/validate/', views.site_import_validate, name='site_import_validate'),
    path('sites/import/<int:pk>/execute/', views.site_import_execute, name='site_import_execute'),
    path('sites/import/<int:pk>/rapport/', views.site_import_download_rapport, name='site_import_download_rapport'),
    path('sites/import/<int:pk>/erreurs/', views.site_import_download_erreurs, name='site_import_download_erreurs'),
    path('sites/import/<int:pk>/status/', views.site_import_api_status, name='site_import_api_status'),

    # Export Sites
    path('sites/export/', views.site_export_excel, name='site_export_excel'),
    path('sites/export/simple/', views.site_export_excel_simple, name='site_export_excel_simple'),

    # Templates
    path('templates/sites/', views.template_import_sites_download, name='template_import_sites_download'),
]

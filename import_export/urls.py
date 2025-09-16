from django.urls import path
from . import views

app_name = 'import_export'

urlpatterns = [
    # Dashboard Import/Export
    path('', views.import_export_dashboard, name='dashboard'),
    
    # Imports
    path('imports/', views.import_list, name='import_list'),
    path('imports/create/', views.create_import, name='create_import'),
    path('imports/<int:pk>/', views.import_detail, name='import_detail'),
    path('imports/<int:pk>/download-errors/', views.download_import_errors, name='download_import_errors'),
    
    # Exports
    path('exports/', views.export_list, name='export_list'),
    path('exports/create/', views.create_export, name='create_export'),
    path('exports/<int:pk>/', views.export_detail, name='export_detail'),
    path('exports/<int:pk>/download/', views.download_export, name='download_export'),

    # Import Sites - Nouvelles URLs
    path('sites/import/', views.site_import_list, name='site_import_list'),
    path('sites/import/create/', views.site_import_create, name='site_import_create'),
    path('sites/import/<uuid:pk>/', views.site_import_detail, name='site_import_detail'),
    path('sites/import/<uuid:pk>/analyze/', views.site_import_analyze, name='site_import_analyze'),
    path('sites/import/<uuid:pk>/validate/', views.site_import_validate, name='site_import_validate'),
    path('sites/import/<uuid:pk>/execute/', views.site_import_execute, name='site_import_execute'),
    path('sites/import/<uuid:pk>/rapport/', views.site_import_download_rapport, name='site_import_download_rapport'),
    path('sites/import/<uuid:pk>/erreurs/', views.site_import_download_erreurs, name='site_import_download_erreurs'),
    path('sites/import/<uuid:pk>/status/', views.site_import_api_status, name='site_import_api_status'),

    # Export Sites
    path('sites/export/', views.site_export_excel, name='site_export_excel'),
    path('sites/export/simple/', views.site_export_excel_simple, name='site_export_excel_simple'),

    # Templates
    path('templates/sites/', views.template_import_sites_download, name='template_import_sites_download'),
]

from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    # Dashboard des rapports
    path('', views.reports_dashboard, name='dashboard'),
    
    # Liste et détail des rapports
    path('list/', views.rapport_list, name='rapport_list'),
    path('detail/<int:pk>/', views.rapport_detail, name='rapport_detail'),
    
    # Génération de rapports
    path('generate/<int:type_id>/', views.generate_report, name='generate_report'),
    
    # Téléchargement
    path('download/<int:pk>/', views.download_report, name='download_report'),
]

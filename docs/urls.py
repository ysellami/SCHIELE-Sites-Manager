from django.urls import path
from . import views

app_name = 'docs'

urlpatterns = [
    # Dashboard Documents
    path('', views.docs_dashboard, name='dashboard'),
    
    # Documents
    path('documents/', views.document_list, name='document_list'),
    path('documents/create/', views.document_create, name='document_create'),
    path('documents/<uuid:uuid>/', views.document_detail, name='document_detail'),
    path('documents/<uuid:uuid>/edit/', views.document_edit, name='document_edit'),
    path('documents/<uuid:uuid>/delete/', views.document_delete, name='document_delete'),
    path('documents/<uuid:uuid>/download/', views.document_download, name='document_download'),
    path('documents/<uuid:uuid>/preview/', views.document_preview, name='document_preview'),
    
    # Catégories
    path('categories/', views.category_list, name='category_list'),
    path('categories/<int:pk>/', views.category_detail, name='category_detail'),
]

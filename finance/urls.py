from django.urls import path
from . import views

app_name = 'finance'

urlpatterns = [
    # Dashboard financier
    path('', views.finance_dashboard, name='dashboard'),
    
    # Budgets
    path('budgets/', views.budget_list, name='budget_list'),
    path('budgets/<int:pk>/', views.budget_detail, name='budget_detail'),
    path('budgets/<int:pk>/validate/', views.budget_validate, name='budget_validate'),
    
    # Factures
    path('factures/', views.facture_list, name='facture_list'),
    path('factures/<int:pk>/', views.facture_detail, name='facture_detail'),
    path('factures/<int:pk>/mark-paid/', views.facture_mark_paid, name='facture_mark_paid'),
    
    # API
    path('api/alerts/', views.financial_alerts_api, name='alerts_api'),
]

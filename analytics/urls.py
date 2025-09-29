from django.urls import path
from . import views

app_name = 'analytics'

urlpatterns = [
    # Dashboard principal
    path('', views.dashboard_view, name='dashboard'),

    # API KPI
    path('api/kpi/refresh/', views.refresh_kpis, name='refresh_kpis'),
    path('api/kpi/status/', views.kpi_status_api, name='kpi_status'),
    path('api/kpi/values/', views.kpi_values_api, name='kpi_values'),
]

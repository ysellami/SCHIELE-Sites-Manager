from django.urls import path
from . import views

app_name = 'sites'

urlpatterns = [
    path('', views.site_list, name='list'),
    path('complete/', views.site_list, name='list_complete'),
    path('filtered/', views.site_list_filtered, name='list_filtered'),
    path('editable/', views.site_list_editable, name='list_editable'),
    path('export/', views.site_export, name='export'),
    path('create/', views.site_create, name='create'),
    path('<int:pk>/', views.site_detail, name='detail'),
    path('<int:pk>/complete/', views.site_detail_complete, name='detail_complete'),
    path('<int:pk>/edit/', views.site_edit, name='edit'),
    path('<int:pk>/delete/', views.site_delete, name='delete'),
    path('<int:pk>/update-field/', views.site_update_field_ajax, name='update_field_ajax'),
    path('<int:pk>/dates-popup/', views.site_dates_popup, name='dates_popup'),
    path('map/', views.site_map, name='map'),

    # API endpoints pour filtres dynamiques
    path('api/provinces/', views.get_provinces_by_region, name='api_provinces_by_region'),
    path('api/filters/', views.get_filter_data, name='api_filter_data'),
]

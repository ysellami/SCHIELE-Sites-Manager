from django.urls import path
from . import views

app_name = 'maps'

urlpatterns = [
    path('', views.map_view, name='view'),
    path('api/sites.geojson', views.sites_geojson, name='sites_geojson'),
]

from django.urls import path
from . import views

app_name = 'tasks'

urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),  # Dashboard comme vue principale
    path('kanban/', views.kanban_view, name='kanban'),
    path('list/', views.task_list, name='list'),
    path('create/', views.task_create, name='create'),
    path('<int:pk>/', views.task_detail, name='detail'),
    path('<int:pk>/edit/', views.task_edit, name='edit'),
    path('<int:pk>/delete/', views.task_delete, name='delete'),
    path('move/', views.task_move, name='move'),
    path('quick-create/', views.task_quick_create, name='quick_create'),
    path('dashboard-data/', views.dashboard_data, name='dashboard_data'),
]

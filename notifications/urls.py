from django.urls import path
from . import views

app_name = 'notifications'

urlpatterns = [
    # Dashboard Notifications
    path('', views.notifications_dashboard, name='dashboard'),
    
    # Notifications
    path('list/', views.notification_list, name='notification_list'),
    path('<uuid:uuid>/', views.notification_detail, name='notification_detail'),
    path('<uuid:uuid>/resend/', views.notification_resend, name='notification_resend'),
    
    # Mes notifications
    path('my/', views.my_notifications, name='my_notifications'),
]

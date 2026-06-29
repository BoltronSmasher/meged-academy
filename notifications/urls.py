# notifications/urls.py

from django.urls import path
from . import views

app_name = 'notifications'

urlpatterns = [
    path('dismiss/<int:pk>/', views.dismiss_notification, name='dismiss'),
    path('mark-read/',        views.mark_all_read,         name='mark_read'),
    path('clear-all/',        views.clear_all_notifications, name='clear_all'),
]
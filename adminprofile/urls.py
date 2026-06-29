# adminprofile/urls.py

from django.urls import path
from . import views

app_name = 'adminprofile'

urlpatterns = [
    path('', views.admin_profile, name='admin_profile'),
]

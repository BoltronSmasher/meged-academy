# users/urls.py
#
# WHAT: Maps five URLs to the five view functions in views.py.
# NOTE: No app_name namespace here — referenced directly in
#       templates and other apps' views.py as bare names (e.g.
#       {% url 'login' %}, redirect('role_redirect')), same pattern
#       as attendance/dashboard/materials.

from django.urls import path
from . import views
from .views import role_redirect_view

urlpatterns = [
    path('register/',      views.register,          name='register'),
    path('login/',         views.user_login,         name='login'),
    path('logout/',        views.user_logout,        name='logout'),
    path('profile/',       views.profile_view,       name='profile'),
    path('role-redirect/', role_redirect_view,       name='role_redirect'),
]

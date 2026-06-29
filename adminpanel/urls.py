# adminpanel/urls.py
#
# WHAT: URL configuration for the adminpanel app.
# HOW:  app_name = 'adminpanel' creates a namespace so the dashboard
#       URL can be referenced as 'adminpanel:admin_dashboard' across
#       the project without clashing with any other app's URL names.
# NOTE: The admin login and logout URLs are registered at the project
#       level (in the root urls.py), not here, because they are
#       standalone pages that sit outside the admin panel's URL prefix
#       and the middleware's PROTECTED_PREFIXES list.

from django.urls import path
from . import views

app_name = 'adminpanel'

urlpatterns = [
    # Dashboard — the root of the admin panel (e.g. /adminpanel/)
    path('', views.admin_dashboard, name='admin_dashboard'),
]

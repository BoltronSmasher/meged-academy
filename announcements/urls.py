# announcements/urls.py
#
# WHAT: Maps URLs to the view functions in views.py.
# HOW:  '' (the app's root address) goes to the list page.
#       '<int:pk>/' goes to the detail page for one announcement —
#       pk is the announcement's ID, captured directly from the URL.
# WHY:  app_name creates a namespace so these URLs can be referenced
#       as 'announcements:announcement_list' etc. without clashing
#       with identically named URLs in other apps (e.g. another app
#       might also have a page called "list").

from django.urls import path
from . import views

app_name = "announcements"

urlpatterns = [
    path('', views.announcement_list, name='announcement_list'),
    path('<int:pk>/', views.announcement_detail, name='announcement_detail'),
]

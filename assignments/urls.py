# assignments/urls.py
#
# WHAT: Maps URLs to the five view functions in views.py.
# HOW:  '' (the app's root) goes to the list page. Every other
#       path starts with the assignment's ID (<int:pk>), followed
#       by the specific action: viewing detail, submitting,
#       viewing the file inline, or downloading the file.
# WHY:  app_name namespaces these URLs so they're referenced as
#       'assignments:assignment_list' etc., avoiding clashes with
#       identically named URLs in other apps.

from django.urls import path
from . import views

app_name = "assignments"

urlpatterns = [
    path("",                   views.assignment_list,     name="assignment_list"),
    path("<int:pk>/",          views.assignment_detail,   name="assignment_detail"),
    path("<int:pk>/submit/",   views.assignment_submit,   name="assignment_submit"),
    path("<int:pk>/view/",     views.assignment_view,     name="assignment_view"),
    path("<int:pk>/download/", views.assignment_download, name="assignment_download"),
]

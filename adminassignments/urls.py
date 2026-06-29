# adminassignments/urls.py
#
# WHAT: Six admin assignment routes, all under the
#       adminassignments/ prefix set in myschool/urls.py.

from django.urls import path
from . import views

app_name = "adminassignments"

urlpatterns = [
    path("",                          views.admin_assignment_list,        name="assignment_list_admin"),
    path("create/",                   views.admin_assignment_create,      name="assignment_create"),
    path("<int:pk>/edit/",            views.admin_assignment_edit,        name="assignment_edit"),
    path("<int:pk>/delete/",          views.admin_assignment_delete,      name="assignment_delete"),
    path("<int:pk>/submissions/",     views.admin_assignment_submissions, name="assignment_submissions"),
    path("submission/<int:pk>/grade/", views.admin_submission_grade,      name="submission_grade"),
]

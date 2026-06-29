# adminattendance/urls.py
#
# WHAT: Three admin attendance routes, all under the
#       admin-attendance/ prefix set in myschool/urls.py.

from django.urls import path
from . import views

app_name = 'adminattendance'

urlpatterns = [
    path('',                    views.attendance_list_admin,      name='attendance_list_admin'),
    path('bulk-delete/',        views.bulk_delete_attendance,     name='bulk_delete_attendance'),
    path('delete/<int:pk>/',    views.confirm_delete_attendance,  name='confirm_delete_attendance'),
]

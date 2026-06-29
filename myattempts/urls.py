# myattempts/urls.py
#
# WHAT: Maps a single URL — the app's root — to my_attempts.
# WHY:  app_name is REQUIRED here because the template references
#       this URL with a namespace prefix: {% url 'myattempts:my_attempts' %}.
#       Without app_name set, that lookup would fail with a
#       NoReverseMatch error — unlike attendance/dashboard/materials,
#       which have no namespace because their templates reference
#       URLs without a prefix (e.g. {% url 'attendance_list' %}).

from django.urls import path
from . import views

app_name = "myattempts"

urlpatterns = [
    path('', views.my_attempts, name='my_attempts'),
]

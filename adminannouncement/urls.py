# adminannouncement/urls.py
#
# WHAT: Five admin announcement routes, all under the
#       admin-announcements/ prefix set in myschool/urls.py.
# NOTE: app_name here is 'adminannouncements' (plural), but
#       myschool/urls.py includes this file with
#       namespace='adminannouncement' (singular) — the explicit
#       namespace kwarg on include() always wins over app_name, so
#       every working {% url %} / redirect() in this app uses the
#       singular form. Some places in this app's own templates
#       still reference the plural 'adminannouncements:' namespace
#       (announcement_list_admin.html, in the edit/delete/bulk-
#       delete links) — those will raise NoReverseMatch and need
#       to be changed to 'adminannouncement:' to match.

from django.urls import path
from . import views

app_name = 'adminannouncements'

urlpatterns = [
    path('',                 views.announcement_list_admin,       name='announcement_list_admin'),
    path('create/',          views.create_announcement,           name='create_announcement'),
    path('bulk-delete/',     views.bulk_delete_announcements,     name='bulk_delete_announcements'),
    path('<int:pk>/edit/',   views.edit_announcement,             name='edit_announcement'),
    path('<int:pk>/delete/', views.delete_announcement,           name='delete_announcement'),
]

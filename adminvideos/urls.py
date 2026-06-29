# adminvideos/urls.py
#
# WHAT: Maps every URL in the admin video section to its view function
#       in views.py.
# HOW:  Standard CRUD routes (list, upload, edit, delete) are joined by
#       two specialist routes: bulk_action for multi-video operations and
#       stream_video_admin for serving the video file itself with HTTP
#       Range support.
# WHY:  app_name = 'adminvideos' creates a namespace so these URLs can be
#       referenced as 'adminvideos:upload_video_admin' etc. without
#       clashing with identically named URLs in other apps (e.g. a
#       student-facing videos app might also have a route called 'upload').
# NOTE: bulk_action is POST-only (enforced in the view via @require_POST).
#       Placing it at a dedicated path rather than on the list URL keeps
#       the list view clean and makes the intent of each request unambiguous.

from django.urls import path
from . import views

app_name = 'adminvideos'

urlpatterns = [
    # ── Core CRUD ────────────────────────────────────────────────────────────
    path('',                   views.video_list_admin,   name='video_list_admin'),
    path('upload/',            views.upload_video_admin, name='upload_video_admin'),
    path('<int:pk>/edit/',     views.edit_video_admin,   name='edit_video_admin'),
    path('<int:pk>/delete/',   views.delete_video_admin, name='delete_video_admin'),

    # ── Bulk operations ───────────────────────────────────────────────────────
    # WHAT: Receives a POST from the bulk-action form on the list page.
    #       Handles deleting or re-assigning multiple videos at once.
    path('bulk-action/',       views.bulk_action,        name='bulk_action'),

    # ── Video streaming ───────────────────────────────────────────────────────
    # WHAT: Serves the raw video file with HTTP Range header support so that
    #       the browser's <video> element can seek without downloading the
    #       entire file first.
    path('<int:pk>/stream/',   views.stream_video_admin, name='stream_video_admin'),
]

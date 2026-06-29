# myschool/urls.py
#
# WHAT: The project's root URL table — wires every app's URLs into
#       one site, plus a couple of routes that block direct access
#       to protected media files.
# HOW:  Order matters here in a few specific places (noted inline
#       below) because Django tries patterns top to bottom and
#       stops at the first match — a route placed too high or too
#       low can accidentally swallow or shadow another one.

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView
from django.http import Http404
from django.urls import re_path

from adminpanel.views_auth import admin_login_view, admin_logout_view

# Imported directly rather than through include() — see the note
# above the student auth block below for why.
from users import views as user_views


urlpatterns = [

    # ── Django built-in admin ──────────────────────────────────────
    path('django-admin/', admin.site.urls),

    # ── Admin authentication ───────────────────────────────────────
    # WHY: Kept separate from Django's own /django-admin/ login and
    #      from the student login below — admin staff and students
    #      sign in through different forms and land in different
    #      areas (see adminpanel.middleware / users.middleware).
    path('admin-login/',  admin_login_view,  name='admin_login'),
    path('admin-logout/', admin_logout_view, name='admin_logout'),

    # ─────────────────────────────────────────────────────────────
    #  HOME — must be defined before the student auth block below.
    #  path('') matches the empty prefix, so if anything with a
    #  broader catch-all pattern were registered first, this would
    #  never be reached.
    # ─────────────────────────────────────────────────────────────
    path('', TemplateView.as_view(template_name='home.html'), name='home'),

    # ─────────────────────────────────────────────────────────────
    #  Student auth — registered as individual paths rather than
    #  include('users.urls', '') with an empty prefix. An empty-
    #  prefix include here previously caused a redirect loop:
    #  Django kept re-matching '' against both this include and the
    #  home route above, bouncing between the two instead of
    #  settling on one. Listing each view explicitly avoids that.
    # ─────────────────────────────────────────────────────────────
    path('register/',      user_views.register,         name='register'),
    path('login/',         user_views.user_login,        name='login'),
    path('logout/',        user_views.user_logout,       name='logout'),
    path('profile/',       user_views.profile_view,      name='profile'),
    path('role-redirect/', user_views.role_redirect_view, name='role_redirect'),

    # Registered ahead of the frontend apps below purely to keep
    # related routes grouped together near the top of the file —
    # none of the frontend app URLs below actually start with
    # 'notifications/', so this ordering isn't load-bearing, just
    # easier to scan.
    path('notifications/', include('notifications.urls', namespace='notifications')),

    # ── Frontend (student) apps ────────────────────────────────────
    path('materials/',         include('materials.urls')),
    path('quizzes/',              include('quiz.urls',          namespace='quiz')),
    path('myattempts/',        include('myattempts.urls',    namespace='myattempts')),
    path('attendance/',        include('attendance.urls')),
    path('announcements/',     include('announcements.urls', namespace='announcements')),
    path('questions/',         include('questions.urls')),
    path('student-dashboard/', include('dashboard.urls')),
    path('videos/',            include('videos.urls')),
    path('assignments/',       include('assignments.urls',   namespace='assignments')),

    # ── Backend (admin) apps ───────────────────────────────────────
    path('adminpanel/',          include('adminpanel.urls',         namespace='adminpanel')),
    path('admin/profile/',       include('adminprofile.urls',       namespace='adminprofile')),
    path('adminvideos/',         include('adminvideos.urls',        namespace='adminvideos')),
    path('admin-materials/',     include('adminmaterials.urls',     namespace='adminmaterials')),
    path('admin-quiz/',          include('adminquiz.urls',          namespace='adminquiz')),
    path('admin-announcements/', include('adminannouncement.urls',  namespace='adminannouncement')),
    path('admin-attendance/',    include('adminattendance.urls',    namespace='adminattendance')),
    path('admin-questions/',     include('adminquestions.urls',     namespace='adminquestions')),
    path('adminassignments/',    include('adminassignments.urls',   namespace='adminassignments')),

    # ─────────────────────────────────────────────────────────────
    #  Block raw media access — academic_materials specifically.
    #  WHY: Materials are meant to be served only through the
    #       materials app's own download/view endpoints (which can
    #       check permissions first). Without this, anyone who
    #       guesses or finds a file's path under MEDIA_URL could
    #       open it directly, bypassing that check entirely. This
    #       re_path intercepts that prefix before Django's normal
    #       static media serving gets a chance to handle it, and
    #       always raises Http404 instead.
    # ─────────────────────────────────────────────────────────────
    re_path(
        r'^media/academic_materials/(?P<path>.*)$',
        lambda request, path: (_ for _ in ()).throw(Http404())
    ),
]

# Serves everything else under MEDIA_URL normally — but only in
# development. In production this is handled by the web server
# (e.g. Nginx), not Django.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)


# WHAT: Blocks every URL under /protected_media/ outright.
# WHY:  protected_media/ exists on disk for files that should never
#       be served by URL at all (e.g. originals only the admin
#       panel reads directly from the filesystem) — there's no
#       legitimate view that should be serving from this path.
def block_protected(request, path):
    raise Http404("Not Found")

urlpatterns += [
    re_path(r'^protected_media/(?P<path>.*)$', block_protected),
]
# users/middleware.py
# ─────────────────────────────────────────────────────────────────
#  STUDENT AREA SECURITY MIDDLEWARE
#  Ensures all student-facing routes require authentication.
#  Unauthenticated users are redirected to the student login page.
#  Admin users accidentally hitting student routes are allowed through
#  (they may need to impersonate / test) but are shown a warning.
# ─────────────────────────────────────────────────────────────────
#
# WHAT: A Django middleware — code that runs on EVERY request to
#       the site, before it reaches any individual view — that
#       blocks unauthenticated visitors from reaching any
#       student-facing page.
# WHY:  This exists as a single, central safety net rather than
#       relying purely on @login_required on every view. If a
#       developer ever forgot to add @login_required to a new view
#       in one of the protected apps, this middleware still catches
#       it as a second layer of protection, since it checks the URL
#       path itself rather than depending on each view remembering
#       to declare it.
# NOTE: This must be added to MIDDLEWARE in settings.py to actually
#       run — simply defining this class here has no effect on its own.

from django.shortcuts import redirect
from django.conf import settings


# WHAT: Every URL prefix this middleware should protect.
# HOW:  getattr(settings, 'STUDENT_PROTECTED_PREFIXES', [...]) lets
#       this list be overridden from settings.py if needed, while
#       still providing a sensible default covering every
#       student-facing app in the project if settings.py doesn't
#       define its own version.
STUDENT_PROTECTED_PREFIXES = getattr(settings, 'STUDENT_PROTECTED_PREFIXES', [
    '/student-dashboard/',
    '/materials/',
    '/quiz/',
    '/myattempts/',
    '/attendance/',
    '/announcements/',
    '/questions/',
    '/videos/',
    '/assignments/',
    '/notifications/',
    '/profile/',
    '/role-redirect/',
])

LOGIN_URL = getattr(settings, 'LOGIN_URL', '/login/')


class StudentAreaSecurityMiddleware:
    """
    For any student-facing protected URL:
    - Unauthenticated → redirect to student login with ?next=
    - Authenticated staff trying student routes → pass through (staff can preview)
    - Authenticated students → pass through normally
    """

    def __init__(self, get_response):
        # WHAT: Django calls this once when the server starts,
        #       handing this middleware a reference to "the next
        #       thing in the chain" (either another middleware, or
        #       the actual view).
        self.get_response = get_response

    def __call__(self, request):
        # WHAT: Django calls this on every single request.
        # HOW:  If the path is protected and the visitor isn't
        #       logged in, this returns a redirect immediately —
        #       the request never reaches the actual view at all.
        #       Otherwise, self.get_response(request) passes the
        #       request along to continue normally (to the next
        #       middleware, or to the matching view).
        # NOTE: ?next={path} preserves where the student was trying
        #       to go, so the login view can send them straight
        #       there after they successfully sign in, instead of
        #       always landing on a generic page.
        path = request.path_info

        if self._is_protected(path) and not request.user.is_authenticated:
            return redirect(f"{LOGIN_URL}?next={path}")

        return self.get_response(request)

    def _is_protected(self, path):
        # WHAT: True if the request's path starts with any of the
        #       protected prefixes above.
        return any(path.startswith(prefix) for prefix in STUDENT_PROTECTED_PREFIXES)

# adminpanel/middleware.py
#
# WHAT: Custom middleware that silently blocks non-admin users from
#       accessing any URL in the admin area, redirecting them to the
#       admin login page.
# HOW:  On every request the middleware checks whether the path starts
#       with any of the protected prefixes. If it does, it verifies that
#       the user is both authenticated and staff before letting the
#       request continue.
# WHY:  Centralising the access check here means every admin URL is
#       protected automatically — there is no risk of a new view being
#       added to an admin app and accidentally left unguarded.
#
# ─────────────────────────────────────────────────────────────────────
#  ROOT CAUSE OF DOUBLE MESSAGES (and the fix applied here):
#
#  PROBLEM: An earlier version of this middleware called
#  messages.error("Access denied...") before redirecting. The admin
#  then logged in successfully and admin_login_view added
#  messages.success("Welcome back..."). On the next page load Django
#  rendered BOTH messages simultaneously.
#
#  FIX:
#  1. This middleware no longer calls messages.error() at all —
#     it redirects silently, leaving the message queue empty.
#  2. admin_login_view drains the queue with list(_get_messages())
#     before adding its own "Welcome back" message.
#  3. The admin login URL itself is listed in PUBLIC_PATHS so the
#     middleware never intercepts it and creates a redirect loop.
# ─────────────────────────────────────────────────────────────────────

from django.shortcuts import redirect
from django.conf import settings


# ─────────────────────────────────────────────────────────────
# PROTECTED_PREFIXES
#
# WHAT: URL prefixes that require the user to be an authenticated
#       staff member.
# HOW:  Pulled from settings.ADMIN_PROTECTED_PREFIXES if defined,
#       otherwise falls back to the default list below.
# WHY:  Keeping this in settings allows the list to be customised
#       per environment without editing the middleware file.
# ─────────────────────────────────────────────────────────────
PROTECTED_PREFIXES = getattr(settings, 'ADMIN_PROTECTED_PREFIXES', [
    '/adminpanel/',
    '/adminannouncement/',
    '/adminannouncements/',
    '/adminmaterials/',
    '/adminvideos/',
    '/adminquiz/',
    '/adminquestions/',
    '/adminassignments/',
    '/adminattendance/',
    '/admindashboard/',
])

ADMIN_LOGIN_URL = getattr(settings, 'ADMIN_LOGIN_URL', '/admin-login/')

# ─────────────────────────────────────────────────────────────
# PUBLIC_PATHS
#
# WHAT: Paths that are always accessible and never trigger the
#       admin access check, regardless of authentication state.
# WHY:  The login page itself must be public — without this
#       exclusion, an unauthenticated user would be redirected to
#       the login page, which would immediately redirect them to
#       itself, creating an infinite loop.
#       Static files and media are also excluded so they load on
#       every page, including the login form.
# ─────────────────────────────────────────────────────────────
PUBLIC_PATHS = [
    '/admin-login/',
    '/admin-login',
    '/login/',
    '/register/',
    '/static/',
    '/media/',
]


class AdminAreaSecurityMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path_info

        # Always allow public paths through before any checks
        if any(path.startswith(p) for p in PUBLIC_PATHS):
            return self.get_response(request)

        if self._is_protected(path):
            user = request.user

            if not user.is_authenticated:
                # WHAT: Unauthenticated visitor — redirect to login
                #       with the original URL preserved in ?next= so
                #       they land on the right page after signing in.
                # WHY:  No message is added here (see file header for
                #       why that was causing duplicate banners).
                return redirect(f"{ADMIN_LOGIN_URL}?next={path}")

            if not (user.is_staff or user.is_superuser):
                # WHAT: Authenticated student who tried to enter the
                #       admin area — redirect silently.
                # WHY:  Same silent-redirect approach: adding a message
                #       here would stack with the login success message
                #       on the next page load.
                return redirect(f"{ADMIN_LOGIN_URL}?next={path}")

        return self.get_response(request)

    def _is_protected(self, path):
        # WHAT: Returns True if the given path starts with any of the
        #       protected prefixes.
        # HOW:  any() stops at the first match, so this is efficient
        #       even when PROTECTED_PREFIXES has many entries.
        return any(path.startswith(prefix) for prefix in PROTECTED_PREFIXES)

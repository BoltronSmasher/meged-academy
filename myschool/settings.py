"""
Django settings for myschool project.
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# ─────────────────────────────────────────────────────────────────
#  SECURITY
#  WHAT: SECRET_KEY, DEBUG, and ALLOWED_HOSTS all read from
#        environment variables first, falling back to development
#        defaults if those variables aren't set.
#  WHY:  Means the same settings.py works locally (no env vars
#        needed) and in production (env vars override the
#        insecure defaults) without keeping two separate settings
#        files. The fallback SECRET_KEY below is fine for local
#        development only — it must never be the key used in
#        production, since anyone with the source code would know it.
# ─────────────────────────────────────────────────────────────────
SECRET_KEY = os.environ.get(
    'DJANGO_SECRET_KEY',
    'django-insecure-i-9yg0$stm4#&k5v3z115zp-2b1m2lyxm0*m@t41bip@m$7p2c'
)

DEBUG = os.environ.get('DJANGO_DEBUG', 'True') == 'True'

ALLOWED_HOSTS = os.environ.get('DJANGO_ALLOWED_HOSTS', 'localhost 127.0.0.1').split()


# ─────────────────────────────────────────────────────────────────
#  INSTALLED APPS
#  Grouped to mirror the project's actual structure: shared apps
#  first, then every student-facing app, then its admin-side
#  counterpart. Most frontend apps below have a matching
#  adminXxx app that manages the same data from Mission Control.
# ─────────────────────────────────────────────────────────────────
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    'notifications',

    # Frontend (Student) Apps
    'users',
    'materials',
    'attendance',
    'announcements',
    'questions',
    'dashboard',
    'videos',
    'quiz',
    'myattempts',
    'assignments',
    'maintenance',

    # Backend (Admin) Apps
    'adminpanel',
    'adminprofile',
    'adminvideos',
    'adminmaterials',
    'adminquiz',
    'adminannouncement',
    'adminattendance',
    'adminquestions',
    'adminassignments',
]


# ─────────────────────────────────────────────────────────────────
#  MIDDLEWARE
#  WHAT: Django's standard middleware stack, plus two custom ones
#        appended at the end.
#  HOW:  SecurityMiddleware stays first, as Django recommends, so
#        its security headers apply before anything else runs.
#  WHY:  The two custom middlewares are added last rather than
#        mixed in earlier — by the time they run, session and auth
#        middleware have already attached request.user, which is
#        what they both depend on to decide whether to block a
#        request (see settings below: ADMIN_PROTECTED_PREFIXES /
#        STUDENT_PROTECTED_PREFIXES / PUBLIC_URLS).
# ─────────────────────────────────────────────────────────────────
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',

    # Custom: locks every /adminXxx/ route behind admin login, and
    # every student route behind student login — see the prefix
    # lists further down this file for exactly which URLs each one
    # covers.
    'adminpanel.middleware.AdminAreaSecurityMiddleware',
    'users.middleware.StudentAreaSecurityMiddleware',
]

ROOT_URLCONF = 'myschool.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                # Makes 'notifications' and 'unread_count' available
                # in every template automatically — see
                # notifications/context_processors.py.
                'notifications.context_processors.student_notifications',
            ],
        },
    },
]

WSGI_APPLICATION = 'myschool.wsgi.application'


# ─────────────────────────────────────────────────────────────────
#  DATABASE
#  SQLite for development/defense — fine for a single-server
#  project like this. Swapping ENGINE/NAME (and adding USER/
#  PASSWORD/HOST) is all that's needed to move to Postgres later;
#  nothing else in the project depends on which database is used.
# ─────────────────────────────────────────────────────────────────
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}


# ─────────────────────────────────────────────────────────────────
#  PASSWORD VALIDATION
# ─────────────────────────────────────────────────────────────────
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]


# ─────────────────────────────────────────────────────────────────
#  INTERNATIONALISATION
# ─────────────────────────────────────────────────────────────────
LANGUAGE_CODE = 'en-us'

# Set to the school's actual timezone rather than UTC, so
# auto_now_add timestamps (assignment due dates, submission times,
# notification created_at, etc.) display correctly without every
# template having to convert from UTC itself.
TIME_ZONE = 'Africa/Lagos'

USE_I18N = True
USE_TZ   = True


# ─────────────────────────────────────────────────────────────────
#  STATIC FILES
# ─────────────────────────────────────────────────────────────────
STATIC_URL  = '/static/'
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')
STATICFILES_DIRS = [os.path.join(BASE_DIR, 'static')]

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# ─────────────────────────────────────────────────────────────────
#  AUTH
#  WHAT: A custom user model (rather than Django's default User)
#        and two separate login flows on top of it — one for
#        students, one for admin/instructor staff.
#  WHY:  Both roles share the same CustomUser table (so a single
#        account model handles permissions, profile photos, etc.
#        for everyone) but sign in through different forms and are
#        redirected to different areas of the site afterwards.
# ─────────────────────────────────────────────────────────────────
AUTH_USER_MODEL = 'users.CustomUser'

LOGIN_URL          = '/login/'
LOGIN_REDIRECT_URL = '/role-redirect/'   # sends the user to the student or admin dashboard based on their role

ADMIN_LOGIN_URL = '/admin-login/'


# ─────────────────────────────────────────────────────────────────
#  MEDIA
#  MEDIA_ROOT holds normal uploads (profile photos, etc.) served
#  the standard Django way. PROTECTED_MEDIA_ROOT is a separate
#  folder for files that should never be reachable by direct URL —
#  see the block_protected view in myschool/urls.py.
# ─────────────────────────────────────────────────────────────────
MEDIA_URL  = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

PROTECTED_MEDIA_ROOT = os.path.join(BASE_DIR, 'protected_media')


# ─────────────────────────────────────────────────────────────────
#  SECURITY MIDDLEWARE CONFIG
#  WHAT: The URL prefix lists AdminAreaSecurityMiddleware and
#        StudentAreaSecurityMiddleware check requests against.
#  HOW:  Each middleware checks the request path against its own
#        list and redirects to the right login page if there's no
#        authenticated (and, for admin routes, staff) user — a
#        prefix has to be added here for a new app's URLs to
#        actually be protected; adding the app to urls.py alone
#        does not lock it down on its own.
# ─────────────────────────────────────────────────────────────────

# Admin-protected URL prefixes — requires a logged-in staff user.
ADMIN_PROTECTED_PREFIXES = [
    '/adminpanel/',
    '/admin-dashboard/',
    '/adminannouncement/',
    '/adminannouncements/',
    '/adminmaterials/',
    '/admin-materials/',
    '/adminvideos/',
    '/admin-quiz/',
    '/adminquiz/',
    '/adminquestions/',
    '/admin-questions/',
    '/adminassignments/',
    '/adminattendance/',
    '/admin-attendance/',
    '/admindashboard/',
]

# Student-protected URL prefixes — requires a logged-in user, but
# any authenticated user qualifies (not staff-only like the list above).
STUDENT_PROTECTED_PREFIXES = [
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
]

# Always accessible without being logged in at all.
PUBLIC_URLS = [
    '/',
    '/login/',
    '/register/',
    '/admin/',       # Django's built-in admin
    '/admin-login/',
    '/static/',
    '/media/',
]


# ─────────────────────────────────────────────────────────────────
#  SESSION + CSRF SECURITY
# ─────────────────────────────────────────────────────────────────
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'

# False rather than Django's stricter default — some of the
# project's AJAX calls (e.g. the notification bell's fetch() calls
# in layout.js) need to read the CSRF token via JavaScript to send
# it back in request headers. Setting this True would block that
# read entirely.
CSRF_COOKIE_HTTPONLY = False
CSRF_COOKIE_SAMESITE = 'Lax'

# Switched on for production only — both require HTTPS to actually
# be available, which isn't the case during local development.
# SESSION_COOKIE_SECURE = True
# CSRF_COOKIE_SECURE    = True
# SECURE_HSTS_SECONDS   = 31536000
# SECURE_SSL_REDIRECT   = True
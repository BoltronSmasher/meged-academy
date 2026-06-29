# adminpanel/views_auth.py
#
# WHAT: Authentication views for the admin panel — login and logout.
# HOW:  admin_login_view handles the "Mission Control" login form.
#       admin_logout_view logs the user out and redirects to the
#       admin login page.
# NOTE: These views live in a separate file (views_auth.py) rather
#       than views.py to keep authentication logic separate from the
#       dashboard data logic.

from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.messages import get_messages as _get_messages


# ─────────────────────────────────────────────────────────────
# admin_login_view
#
# WHAT: Renders the admin login form and processes credentials.
# HOW:  On GET, shows the login page. On POST, authenticates the
#       submitted username and password, then checks that the
#       account is both active and a staff member before logging in.
#       On success, the message queue is drained before a "Welcome
#       back" success message is added.
# WHY (message drain):
#       When a non-admin user (or unauthenticated visitor) hit an
#       admin URL, the middleware redirected them to this page. If
#       any stale messages were already queued from that redirect
#       (e.g. from a previous middleware version that called
#       messages.error()), they would appear alongside "Welcome back"
#       on the dashboard. Draining the queue first ensures only one
#       message is ever shown.
# NOTE: If a valid ?next= URL is present in the POST data, the admin
#       is redirected there after login instead of the dashboard home.
#       This is the standard Django "redirect after login" pattern.
# ─────────────────────────────────────────────────────────────
def admin_login_view(request):

    # WHAT: Skip the login form entirely if the admin is already signed in.
    # WHY:  Revisiting /admin-login/ while already authenticated would
    #       show them a blank login form — a confusing experience.
    if request.user.is_authenticated and request.user.is_staff:
        return redirect('adminpanel:admin_dashboard')

    error    = None
    next_url = request.GET.get('next', '')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        next_url = request.POST.get('next', '')

        user = authenticate(request, username=username, password=password)

        if user and user.is_active and user.is_staff:
            login(request, user)

            # WHAT: Drain the Django message queue before adding the
            #       welcome message.
            # WHY:  list() forces evaluation of the lazy iterator,
            #       which clears all pending messages from the queue.
            #       Without this, any messages queued before login
            #       (e.g. an "Access denied" from an older middleware
            #       version) would appear on the dashboard alongside
            #       "Welcome back", showing two banners at once.
            list(_get_messages(request))

            messages.success(
                request,
                f'Welcome back, {user.get_full_name() or user.username}.'
            )
            return redirect(next_url or 'adminpanel:admin_dashboard')

        elif user and user.is_active and not user.is_staff:
            # Valid credentials, but the account is not a staff member
            error = 'Your account does not have administrator access.'
        else:
            # Unrecognised credentials or inactive account
            error = 'Invalid username or password. Please try again.'

    return render(request, 'adminpanel/admin_login.html', {
        'error':    error,
        'next_url': next_url,
    })


# ─────────────────────────────────────────────────────────────
# admin_logout_view
#
# WHAT: Logs the current admin out and redirects to the login page.
# HOW:  Django's logout() clears the session. The redirect target
#       is the named URL 'admin_login', registered at the project
#       level (not inside the adminpanel namespace).
# NOTE: No GET/POST check is needed here — any request to this URL
#       results in a logout, which matches the expected behaviour of
#       a logout link in a nav bar.
# ─────────────────────────────────────────────────────────────
def admin_logout_view(request):
    logout(request)
    return redirect('admin_login')

# notifications/context_processors.py
#
# WHAT: Injects 'notifications' and 'unread_count' into every
#       template's context, so the bell dropdown in layout.html
#       works on any page without each view passing it in manually.
# HOW:  Registered once in settings.py's TEMPLATES['OPTIONS']
#       ['context_processors'] — Django then calls this on every
#       render automatically.
# WHY:  Notification.link is a plain CharField (see models.py),
#       not a ForeignKey to the object it points to — so deleting
#       an assignment or quiz doesn't cascade-delete the
#       notifications that linked to it. Left alone, those would
#       sit in the dropdown forever pointing at a 404. This
#       processor checks each notification's link against the
#       database before rendering and quietly deletes any that
#       point to something that no longer exists.

import re
from .models import Notification


# WHAT: Maps a known link pattern to the (app_label, model_name) it
#       should be checked against.
# HOW:  Add a new tuple here for any new notification type whose
#       link follows the /<app>/<pk>/ shape — patterns without a
#       pk (e.g. a flat /materials/ link) are intentionally left
#       out, since there's nothing per-object to check.
_LINK_PATTERNS = [
    (re.compile(r'^/assignments/(\d+)/$'),  'assignments',   'Assignment'),
    (re.compile(r'^/quiz/(\d+)/$'),         'quiz',          'Quiz'),
    (re.compile(r'^/announcements/(\d+)/$'),'announcements', 'Announcement'),
    (re.compile(r'^/questions/(\d+)/$'),    'questions',     'Question'),
]


def _object_exists(app_label, model_name, pk):
    """Return True if the object exists, False if deleted, True on any error."""
    try:
        from django.apps import apps
        model = apps.get_model(app_label, model_name)
        return model.objects.filter(pk=pk).exists()
    except Exception:
        # An unrecognised app/model name shouldn't delete a
        # notification by accident — treat "can't check" as "still
        # exists" rather than purging it.
        return True


def _purge_stale(notifications):
    """
    Given a list of Notification objects, delete any whose link
    points to a now-deleted object.
    """
    to_delete = []

    for n in notifications:
        link = (n.link or '').strip()
        if not link:
            continue
        for pattern, app, model in _LINK_PATTERNS:
            m = pattern.match(link)
            if m:
                pk = int(m.group(1))
                if not _object_exists(app, model, pk):
                    to_delete.append(n.pk)
                break  # only one pattern can match a given link

    if to_delete:
        Notification.objects.filter(pk__in=to_delete).delete()


def student_notifications(request):
    # WHAT: Runs on every page load for a logged-in user — the
    #       purge above only ever checks a capped batch of 20 rows
    #       per request, not the whole notifications table, so the
    #       extra cost per page stays small and constant regardless
    #       of how many notifications a user has accumulated.
    if not request.user.is_authenticated:
        return {'notifications': [], 'unread_count': 0}

    # WHAT: Pulls 20 (not just the 15 the dropdown shows) before
    #       purging.
    # WHY:  If several of the most recent notifications turn out to
    #       be stale, purging them after fetching only 15 could
    #       leave the dropdown showing fewer than 15 items even
    #       though more real ones exist further down. The extra 5
    #       gives room to purge first and still re-fetch a full 15.
    raw_qs = list(
        Notification.objects.filter(user=request.user).order_by('-created_at')[:20]
    )
    _purge_stale(raw_qs)

    # Re-fetched after the purge, since raw_qs above may now contain
    # pks that no longer exist in the database.
    notifications = Notification.objects.filter(
        user=request.user
    ).order_by('-created_at')[:15]

    unread_count = Notification.objects.filter(
        user=request.user, is_read=False
    ).count()

    return {
        'notifications': notifications,
        'unread_count':  unread_count,
    }
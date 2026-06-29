# notifications/utils.py
#
# WHAT: The two functions every other app calls to raise a
#       notification — they're the only supported way to create a
#       Notification row, so callers never touch the model directly.
#
# Usage anywhere in the codebase:
#
#     from notifications.utils import notify_user, notify_all_students
#
#     # Single user
#     notify_user(request.user, 'question', 'Your question was answered!', link='/questions/5/')
#
#     # All students
#     notify_all_students('announcement', 'New announcement posted', link='/announcements/3/')

from django.contrib.auth import get_user_model
from .models import Notification


User = get_user_model()


def notify_user(user, notif_type, message, link=''):
    """Create a notification for a single user."""
    Notification.objects.create(
        user=user,
        notif_type=notif_type,
        message=message,
        link=link,
    )


def notify_all_students(notif_type, message, link='', exclude_user=None):
    """
    Send a notification to every active, non-staff user.

    exclude_user skips one user from the batch — typically the
    instructor who posted the thing being announced, since they
    don't need a notification about their own post.
    """
    qs = User.objects.filter(is_active=True, is_staff=False)
    if exclude_user:
        qs = qs.exclude(pk=exclude_user.pk)

    # WHAT: Builds every Notification in memory and inserts them in
    #       one bulk_create call.
    # WHY:  Looping with .create() per student would mean one
    #       database round-trip per student — bulk_create does it
    #       in a single query regardless of how many students there
    #       are.
    notifications = [
        Notification(user=u, notif_type=notif_type, message=message, link=link)
        for u in qs
    ]
    Notification.objects.bulk_create(notifications)
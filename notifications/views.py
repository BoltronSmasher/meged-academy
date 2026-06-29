# notifications/views.py
#
# WHAT: Three small endpoints the notification bell calls via
#       fetch() — dismiss one, mark everything read, clear
#       everything. No page is rendered by any of these; they all
#       return JSON straight back to layout.js.

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404

from .models import Notification


# ─────────────────────────────────────────────────────────────
# dismiss_notification
#
# WHAT: Deletes one notification — the × button on a single item.
# HOW:  get_object_or_404 with user=request.user scoped into the
#       lookup, so a student can't dismiss another student's
#       notification just by guessing a pk in the request URL.
# ─────────────────────────────────────────────────────────────
@login_required
@require_POST
def dismiss_notification(request, pk):
    notif = get_object_or_404(Notification, pk=pk, user=request.user)
    notif.delete()
    unread = Notification.objects.filter(user=request.user, is_read=False).count()
    return JsonResponse({'ok': True, 'unread_count': unread})


# ─────────────────────────────────────────────────────────────
# mark_all_read
#
# WHAT: Flips is_read on every unread notification for this user.
# WHY:  Called the moment the bell dropdown is opened (see
#       layout.js) — read state resets on open rather than needing
#       a separate "mark all read" button.
# ─────────────────────────────────────────────────────────────
@login_required
@require_POST
def mark_all_read(request):
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    return JsonResponse({'ok': True})


# ─────────────────────────────────────────────────────────────
# clear_all_notifications
#
# WHAT: Deletes every notification belonging to this user — the
#       dropdown's "Clear all" button.
# ─────────────────────────────────────────────────────────────
@login_required
@require_POST
def clear_all_notifications(request):
    Notification.objects.filter(user=request.user).delete()
    return JsonResponse({'ok': True, 'unread_count': 0})
# adminannouncement/views.py
#
# WHAT: Five views covering the full announcement workflow from
#       Mission Control — list/filter/paginate, create, edit,
#       delete, and bulk delete.
# HOW:  Announcement itself lives in the announcements app (the
#       student-facing one); this app only adds the admin-side
#       views and form on top of that same model.

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.db import models as dj_models
from django.core.paginator import Paginator
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import datetime, timedelta

from announcements.models import Announcement
from notifications.utils import notify_all_students
from .forms import AnnouncementForm

User = get_user_model()


def is_admin(user):
    """Gate used by every view below — staff only, no anonymous access."""
    return user.is_authenticated and user.is_staff


# ─────────────────────────────────────────────────────────────
#  ANNOUNCEMENT LIST (admin view)
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def announcement_list_admin(request):
    qs = Announcement.objects.all().order_by('-created_at')

    query = request.GET.get('q', '').strip()
    if query:
        qs = qs.filter(
            dj_models.Q(title__icontains=query) |
            dj_models.Q(message__icontains=query)
        )

    # Filtered by user id rather than username — the dropdown only
    # lists users who've actually posted an announcement, so the id
    # is always valid and avoids ambiguity between two instructors
    # sharing a similar display name.
    instructor_filter = request.GET.get('instructor', '').strip()
    if instructor_filter:
        qs = qs.filter(posted_by__id=instructor_filter)

    selected_category = request.GET.get('category', '').strip()
    if selected_category:
        qs = qs.filter(category=selected_category)

    date_filter = request.GET.get('date_filter', '')
    start_date  = request.GET.get('start_date', '')
    end_date    = request.GET.get('end_date', '')

    if date_filter == '7_days':
        qs = qs.filter(created_at__gte=timezone.now() - timedelta(days=7))
    elif date_filter == '30_days':
        qs = qs.filter(created_at__gte=timezone.now() - timedelta(days=30))
    elif date_filter == 'custom' and start_date:
        try:
            start = datetime.strptime(start_date, '%Y-%m-%d')
            # end_date is optional — without one, the range still
            # needs an upper bound, so it defaults to "now" instead
            # of leaving the filter open-ended.
            if end_date:
                end = datetime.strptime(end_date, '%Y-%m-%d') + timedelta(days=1)
            else:
                end = timezone.now() + timedelta(days=1)
            qs = qs.filter(created_at__range=(start, end))
        except ValueError:
            # Malformed date from a hand-edited URL — filter is
            # silently skipped rather than crashing the page.
            pass

    paginator = Paginator(qs, 5)
    page_obj  = paginator.get_page(request.GET.get('page'))

    # Only users who've posted at least one announcement appear in
    # the instructor dropdown — no point listing staff who've never
    # authored anything there is to filter by.
    all_instructors = (
        User.objects
        .filter(announcement_set__isnull=False)
        .distinct()
        .order_by('username')
    )

    return render(request, 'adminannouncement/announcement_list_admin.html', {
        'page_obj':             page_obj,
        'query':                query,
        'all_instructors':      all_instructors,
        'instructor_filter':    instructor_filter,
        'date_filter':          date_filter,
        'start_date':           start_date,
        'end_date':             end_date,
        'selected_category':    selected_category,
        'category_choices':     Announcement.CATEGORY_CHOICES,
        'total_count':          Announcement.objects.count(),
    })


# ─────────────────────────────────────────────────────────────
#  CREATE ANNOUNCEMENT
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def create_announcement(request):
    if request.method == 'POST':
        form = AnnouncementForm(request.POST)
        if form.is_valid():
            ann            = form.save(commit=False)
            ann.posted_by  = request.user
            ann.save()

            # exclude_user=request.user — the instructor who posted
            # it doesn't need a notification about their own post.
            notify_all_students(
                notif_type='announcement',
                message=f'📢 New announcement: "{ann.title}"',
                link=f'/announcements/{ann.pk}/',
                exclude_user=request.user,
            )

            messages.success(request, f'Announcement "{ann.title}" posted.')
            return redirect('adminannouncement:announcement_list_admin')
    else:
        form = AnnouncementForm()

    return render(request, 'adminannouncement/create_announcement.html', {'form': form})


# ─────────────────────────────────────────────────────────────
#  EDIT ANNOUNCEMENT
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def edit_announcement(request, pk):
    ann = get_object_or_404(Announcement, pk=pk)
    if request.method == 'POST':
        form = AnnouncementForm(request.POST, instance=ann)
        if form.is_valid():
            form.save()
            messages.success(request, 'Announcement updated.')
            return redirect('adminannouncement:announcement_list_admin')
    else:
        form = AnnouncementForm(instance=ann)

    return render(request, 'adminannouncement/edit_announcement.html', {
        'form': form,
        'announcement': ann,
    })


# ─────────────────────────────────────────────────────────────
#  DELETE ANNOUNCEMENT
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def delete_announcement(request, pk):
    ann = get_object_or_404(Announcement, pk=pk)
    if request.method == 'POST':
        title = ann.title
        ann.delete()
        messages.success(request, f'Announcement "{title}" deleted.')
        return redirect('adminannouncement:announcement_list_admin')

    # GET just shows the confirmation page — delete only happens on
    # the POST above, so visiting this URL directly can never
    # destroy data by itself.
    return render(request, 'adminannouncement/delete_announcement.html', {
        'announcement': ann,
    })


# ─────────────────────────────────────────────────────────────
#  BULK DELETE ANNOUNCEMENTS
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def bulk_delete_announcements(request):
    if request.method == 'POST':
        ids = request.POST.getlist('selected_ids')
        if ids:
            deleted_count, _ = Announcement.objects.filter(pk__in=ids).delete()
            messages.success(request, f'{deleted_count} announcement{"s" if deleted_count != 1 else ""} deleted.')
        else:
            messages.warning(request, 'No announcements were selected.')
    return redirect('adminannouncement:announcement_list_admin')

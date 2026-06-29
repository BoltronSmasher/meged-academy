# announcements/views.py
#
# WHAT: Two view functions, one per page.
# HOW:  announcement_list   — main page, filters and lists announcements
#       announcement_detail — full reading page for a single announcement

from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.utils import timezone
from datetime import timedelta, datetime

from .models import Announcement


# ─────────────────────────────────────────────────────────────
# announcement_list
#
# WHAT: Builds the filtered, paginated list of announcements shown
#       on the main page.
# HOW:  Reads search/instructor/category/date values from the URL,
#       narrows the queryset step by step, then splits the result
#       into pages of 9 using Django's Paginator.
# WHY:  Reading filters from the URL (rather than from a session or
#       hidden form state) means the exact same filtered view can be
#       reloaded, bookmarked, or shared as a link.
# NOTE: @login_required blocks access for anyone not logged in —
#       they're redirected to the login page before this code runs.
# ─────────────────────────────────────────────────────────────
@login_required
def announcement_list(request):
    qs = Announcement.objects.all().order_by('-created_at')

    search            = request.GET.get('search', '').strip()
    instructor        = request.GET.get('instructor', '').strip()
    selected_category = request.GET.get('category', '').strip()
    date_filter       = request.GET.get('date_filter', '')
    date_from         = request.GET.get('date_from', '').strip()
    date_to           = request.GET.get('date_to', '').strip()

    if search:
        qs = qs.filter(
            Q(title__icontains=search) |
            Q(message__icontains=search)
        )

    if instructor:
        qs = qs.filter(
            Q(posted_by__username__icontains=instructor)   |
            Q(posted_by__first_name__icontains=instructor) |
            Q(posted_by__last_name__icontains=instructor)
        )

    if selected_category:
        qs = qs.filter(category=selected_category)

    now = timezone.now()
    if date_filter == '7_days':
        qs = qs.filter(created_at__gte=now - timedelta(days=7))
    elif date_filter == '30_days':
        qs = qs.filter(created_at__gte=now - timedelta(days=30))
    elif date_filter == 'custom':
        # WHAT: Parses the custom from/to dates inside a try/except.
        # WHY:  A URL can be typed or edited by hand, so date_from
        #       might not be a valid date (e.g. "banana" or a wrong
        #       format). Without this safety net, an invalid value
        #       would crash the page with an error screen. With it,
        #       a bad value is simply skipped and the page loads normally.
        if date_from:
            try:
                qs = qs.filter(
                    created_at__date__gte=datetime.strptime(date_from, '%Y-%m-%d').date()
                )
            except ValueError:
                pass
        if date_to:
            try:
                qs = qs.filter(
                    created_at__date__lte=datetime.strptime(date_to, '%Y-%m-%d').date()
                )
            except ValueError:
                pass

    page      = request.GET.get('page', 1)
    paginator = Paginator(qs, 9)
    page_obj  = paginator.get_page(page)

    # WHAT: Copies the current filters into qs_prefix for use in
    #       pagination links, with 'page' removed.
    # WHY:  Each page link adds its own page number, so leaving the
    #       old one in would create a duplicate/conflicting value
    #       in the URL (e.g. ?page=1&page=2).
    params = request.GET.copy()
    params.pop('page', None)
    qs_prefix = params.urlencode()

    return render(request, 'announcements/announcement_list.html', {
        'page_obj':            page_obj,
        'search_query':        search,
        'selected_instructor': instructor,
        'selected_category':   selected_category,
        'date_filter':         date_filter,
        'date_from':           date_from,
        'date_to':             date_to,
        'qs_prefix':           qs_prefix,
    })


# ─────────────────────────────────────────────────────────────
# announcement_detail
#
# WHAT: Loads and displays one announcement by its ID (pk).
# HOW:  get_object_or_404 looks up the announcement; if no match
#       is found, it automatically returns a "Page Not Found"
#       response instead of continuing.
# WHY:  Without this, visiting a non-existent ID (e.g. an
#       announcement that was deleted) would cause an unhandled
#       error instead of a clean, expected "not found" page.
# NOTE: @login_required blocks access for anyone not logged in.
# ─────────────────────────────────────────────────────────────
@login_required
def announcement_detail(request, pk):
    ann = get_object_or_404(Announcement, pk=pk)
    return render(request, 'announcements/announcement_detail.html', {
        'announcement': ann,
    })

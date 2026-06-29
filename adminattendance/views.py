# adminattendance/views.py
#
# WHAT: Three views — the main register (date-grouped, filterable,
#       paginated), bulk delete, and single-record delete.
# HOW:  Attendance rows live in the attendance app's model; this
#       app only adds admin-side views on top of it. The register
#       is built by joining every student against every date that
#       has any record, so absent students still appear in the
#       table rather than being silently omitted.

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import user_passes_test
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q, Count
from django.core.paginator import Paginator
from django.contrib.auth import get_user_model
from datetime import datetime, timedelta, date
from attendance.models import Attendance

User = get_user_model()


def is_admin(user):
    """Gate used by every view below — staff only, no anonymous access."""
    return user.is_authenticated and user.is_staff


# ─────────────────────────────────────────────────────────────
#  _heatmap_data
#
# WHAT: Returns a list of dicts — one per day for the last `days`
#       days — with the student attendance count and a 0-5 colour
#       intensity level for the heatmap rendered in the template.
# HOW:  Counts student-only records (is_staff=False) per date in
#       one query, then walks the date range day by day.
# WHY:  The level is normalised against the single busiest day
#       (max_count) rather than a hardcoded ceiling, so the
#       heatmap's colour range is always meaningful regardless
#       of how many students the school has.
# ─────────────────────────────────────────────────────────────
def _heatmap_data(days=60):
    today = date.today()
    start = today - timedelta(days=days - 1)
    qs = (
        Attendance.objects
        .filter(date__gte=start, date__lte=today, user__is_staff=False)
        .values('date')
        .annotate(count=Count('id'))
    )
    counts = {row['date']: row['count'] for row in qs}
    max_count = max(counts.values(), default=1)
    result = []
    for i in range(days):
        d     = start + timedelta(days=i)
        count = counts.get(d, 0)
        level = 0 if count == 0 else min(5, max(1, round(count / max_count * 5)))
        result.append({'date': d.strftime('%b %d'), 'count': count, 'level': level})
    return result


# ─────────────────────────────────────────────────────────────
#  _build_register
#
# WHAT: Turns a flat attendance queryset into a list of date
#       groups, each containing one row per student (present
#       or absent).
# HOW:  Groups records by date into a dict keyed by user_id
#       first, then iterates the all_students list for every
#       date to produce a consistent row order.
# WHY:  Absent students must still appear — simply listing only
#       the students who have a record would hide who was absent
#       and make the register meaningless as a roll call.
# ─────────────────────────────────────────────────────────────
def _build_register(attendance_qs, all_students):
    from collections import defaultdict
    by_date = defaultdict(dict)
    for rec in attendance_qs.select_related('user'):
        by_date[rec.date][rec.user_id] = rec

    groups = []
    for d in sorted(by_date.keys(), reverse=True):
        present_map = by_date[d]
        rows = []
        for student in all_students:
            record = present_map.get(student.pk)
            rows.append({
                'student':    student,
                'record':     record,
                'is_present': record is not None,
            })
        groups.append({
            'date':          d,
            'date_display':  d.strftime('%A, %b %d %Y'),
            'present_count': len(present_map),
            'absent_count':  len(all_students) - len(present_map),
            'rows':          rows,
        })
    return groups


# ─────────────────────────────────────────────────────────────
#  attendance_list_admin
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def attendance_list_admin(request):
    query     = request.GET.get('q', '').strip()
    date_from = request.GET.get('date_from', '')
    date_to   = request.GET.get('date_to', '')

    all_students = (
        User.objects
        .filter(is_staff=False, is_active=True)
        .order_by('first_name', 'last_name', 'username')
    )
    if query:
        all_students = all_students.filter(
            Q(username__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query)
        )

    records = Attendance.objects.filter(user__is_staff=False)
    if date_from:
        try:
            records = records.filter(date__gte=datetime.strptime(date_from, '%Y-%m-%d').date())
        except ValueError:
            messages.error(request, 'Invalid "from" date format.')
    if date_to:
        try:
            records = records.filter(date__lte=datetime.strptime(date_to, '%Y-%m-%d').date())
        except ValueError:
            messages.error(request, 'Invalid "to" date format.')

    # NOTE: _build_register pulls every matching record into memory
    # to build the date groups before paginating. Perfectly fine at
    # school scale (hundreds of students, daily records) — would
    # need rethinking for tens of thousands of records.
    all_groups  = _build_register(records, list(all_students))
    paginator   = Paginator(all_groups, 7)
    groups_page = paginator.get_page(request.GET.get('page'))

    today           = date.today()
    week_start      = today - timedelta(days=today.weekday())
    total_students  = User.objects.filter(is_staff=False, is_active=True).count()
    today_count     = Attendance.objects.filter(date=today, user__is_staff=False).count()
    this_week_count = Attendance.objects.filter(date__gte=week_start, user__is_staff=False).count()
    total_records   = Attendance.objects.filter(user__is_staff=False).count()

    return render(request, 'adminattendance/attendance_list.html', {
        'groups_page':     groups_page,
        'query':           query,
        'date_from':       date_from,
        'date_to':         date_to,
        'total_records':   total_records,
        'total_students':  total_students,
        'today_count':     today_count,
        'this_week_count': this_week_count,
        'heatmap_days':    _heatmap_data(days=60),
    })


# ─────────────────────────────────────────────────────────────
#  bulk_delete_attendance
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def bulk_delete_attendance(request):
    if request.method == 'POST':
        ids = request.POST.getlist('selected_ids')
        if ids:
            # user__is_staff=False scopes the delete to student
            # records only — an attacker who crafts their own POST
            # with an admin record's pk can't use this endpoint to
            # delete it.
            deleted, _ = Attendance.objects.filter(pk__in=ids, user__is_staff=False).delete()
            messages.success(request, f'{deleted} record{"s" if deleted != 1 else ""} deleted.')
        else:
            messages.warning(request, 'No records were selected.')
    return redirect('adminattendance:attendance_list_admin')


# ─────────────────────────────────────────────────────────────
#  confirm_delete_attendance
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def confirm_delete_attendance(request, pk):
    # user__is_staff=False in the lookup means the URL can't be
    # used to delete an admin user's own attendance row (same
    # guard as the bulk delete above).
    record = get_object_or_404(Attendance, pk=pk, user__is_staff=False)
    if request.method == 'POST':
        record.delete()
        messages.success(request, 'Attendance record deleted.')
        return redirect('adminattendance:attendance_list_admin')
    return render(request, 'adminattendance/confirm_delete_attendance.html', {'record': record})

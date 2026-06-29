# attendance/views.py

import json
from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.contrib import messages

from .models import Attendance


@login_required
def attendance_list(request):
    today     = timezone.now().date()
    all_qs    = Attendance.objects.filter(user=request.user)

    # ── Stats ──
    total_days       = all_qs.count()
    this_month_count = all_qs.filter(date__year=today.year, date__month=today.month).count()
    week_start       = today - timedelta(days=today.weekday())
    this_week_count  = all_qs.filter(date__gte=week_start).count()
    thirty_ago       = today - timedelta(days=29)
    days_attended    = all_qs.filter(date__gte=thirty_ago).count()
    attendance_rate  = round((days_attended / 30) * 100)

    # ── Current streak ──
    current_streak = 0
    check = today
    while all_qs.filter(date=check).exists():
        current_streak += 1
        check -= timedelta(days=1)

    # ── Today's attendance status ──
    marked_today = all_qs.filter(date=today).exists()

    # ── All attended dates for calendar ──
    all_dates           = list(all_qs.values_list('date', flat=True))
    attended_dates_json = json.dumps([d.strftime('%Y-%m-%d') for d in all_dates])

    return render(request, 'attendance/attendance_list.html', {
        'total_days':          total_days,
        'this_month_count':    this_month_count,
        'this_week_count':     this_week_count,
        'attendance_rate':     attendance_rate,
        'current_streak':      current_streak,
        'marked_today':        marked_today,
        'attended_dates_json': attended_dates_json,
        'today_str':           today.strftime('%A, %B %d, %Y'),
    })


@login_required
@require_POST
def mark_attendance(request):
    """AJAX + form-POST endpoint. Creates today's attendance if not already marked."""
    today = timezone.now().date()
    obj, created = Attendance.objects.get_or_create(
        user=request.user,
        date=today,
    )

    # Handle AJAX calls (fetch from JS)
    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or \
       request.content_type == 'application/json':
        return JsonResponse({
            'success': True,
            'created': created,
            'message': 'Attendance marked!' if created else 'Already marked today.',
        })

    # Standard form POST fallback
    if created:
        messages.success(request, '✅ Attendance marked for today!')
    else:
        messages.info(request, 'You have already marked attendance today.')
    return redirect('attendance_list')
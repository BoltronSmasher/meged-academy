# adminpanel/views.py
#
# WHAT: Single view function — admin_dashboard — that aggregates KPI
#       statistics, chart data, and activity feeds from every other
#       app in the project and passes them to the dashboard template.
# HOW:  Four private helper functions do the heavy lifting:
#         _sparkline_points — SVG polyline string for the student graph
#         _countdown_label  — human-readable due-date urgency label
#         _recent_activity  — merged cross-app timeline of recent events
#         _humanize         — converts a timedelta to "Xm ago" / "Xh ago"
#         _subject_content_stats — per-subject bar chart data
#       admin_dashboard calls them all and bundles the results into
#       the template context.
# NOTE: After adding a new app to the project, import its models here
#       and add its data to the relevant sections of admin_dashboard.

from django.shortcuts import render
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.db.models import Count, Q
from datetime import timedelta, datetime

# ── Import every model you've built ──────────────────────────────
from announcements.models import Announcement          # adminannouncement
from materials.models import AcademicMaterial          # adminmaterials
from videos.models import Video                        # adminvideos
from quiz.models import Quiz, Question                 # adminquiz
from questions.models import Question as SQuestion     # adminquestions
from assignments.models import Assignment, Submission  # adminassignments
from attendance.models import Attendance               # adminattendance

User = get_user_model()


# ─────────────────────────────────────────────────────────────
# is_admin
#
# WHAT: Gate function used by @user_passes_test on admin_dashboard.
# HOW:  Returns True only when the user is both authenticated and
#       marked as staff (is_staff).
# WHY:  Checking is_authenticated first prevents an AnonymousUser
#       from reaching is_staff, which would raise an AttributeError.
# ─────────────────────────────────────────────────────────────
def is_admin(user):
    return user.is_authenticated and user.is_staff


# ─────────────────────────────────────────────────────────────
# SUBJECT_COLORS
#
# WHAT: Ordered list of colour names used to assign a CSS class
#       to each subject in the bar chart.
# HOW:  Applied with `i % len(SUBJECT_COLORS)` so the colours
#       cycle if there are more subjects than colours.
# ─────────────────────────────────────────────────────────────
SUBJECT_COLORS = ['blue', 'cyan', 'purple', 'green', 'amber', 'rose']


# ─────────────────────────────────────────────────────────────
# _sparkline_points
#
# WHAT: Builds an SVG <polyline> points string representing the
#       number of new student registrations over the last `days` days.
# HOW:  Counts registrations per day, normalises each count against
#       the daily maximum, then maps to pixel coordinates within a
#       width × height bounding box.
# WHY:  Generating the points string here (in Python) means the
#       template only needs a single {{ student_sparkline }} variable
#       — no JavaScript is needed to draw the line.
# NOTE: max_c is floored to 1 to prevent a ZeroDivisionError on days
#       when no students registered.
# ─────────────────────────────────────────────────────────────
def _sparkline_points(qs_dates, days=7, width=80, height=40):
    today  = timezone.now().date()
    counts = []
    for i in range(days):
        d = today - timedelta(days=days - 1 - i)
        counts.append(qs_dates.filter(date_joined__date=d).count())

    max_c  = max(counts) if max(counts) > 0 else 1
    points = []
    for i, c in enumerate(counts):
        x = int(i * width / (days - 1))
        y = int(height - (c / max_c) * (height - 4))
        points.append(f"{x},{y}")
    return " ".join(points)


# ─────────────────────────────────────────────────────────────
# _countdown_label
#
# WHAT: Returns a human-readable time-remaining label and an urgency
#       class name for a given assignment due date.
# HOW:  Computes the delta between now and the due date in seconds,
#       then maps ranges to labels and CSS class names:
#         < 0 s      → "Overdue" / "urgent"
#         < 24 h     → "Xh left" / "urgent"
#         < 72 h     → "Xd left" / "soon"
#         otherwise  → "Xd left" / "ok"
# WHY:  Doing this in Python keeps the template free of date
#       arithmetic — it just outputs {{ a.countdown }} and
#       applies {{ a.urgency_class }} as a CSS modifier.
# ─────────────────────────────────────────────────────────────
def _countdown_label(due_date):
    now           = timezone.now()
    delta         = due_date - now
    total_seconds = int(delta.total_seconds())

    if total_seconds < 0:
        return "Overdue", "urgent"
    elif total_seconds < 86400:          # < 24 hours
        hours = total_seconds // 3600
        return f"{hours}h left", "urgent"
    elif total_seconds < 3 * 86400:     # < 3 days
        days = total_seconds // 86400
        return f"{days}d left", "soon"
    else:
        days = total_seconds // 86400
        return f"{days}d left", "ok"


# ─────────────────────────────────────────────────────────────
# _recent_activity
#
# WHAT: Merges recent events from all apps into one chronological
#       activity feed, capped at `limit` entries.
# HOW:  Pulls the most recent rows from each model separately (small
#       individual queries), builds a flat list of event dicts,
#       sorts by datetime descending, then slices to `limit`.
# WHY:  A single cross-app ORM query would require a complex UNION
#       or raw SQL. Fetching a small number of rows from each model
#       individually is simpler, readable, and fast enough at the
#       scale of a school platform.
# NOTE: Each event dict carries a '_dt' key used only for sorting —
#       it is not passed to the template.
# ─────────────────────────────────────────────────────────────
def _recent_activity(limit=18):
    now    = timezone.now()
    events = []

    # Announcements posted
    for a in Announcement.objects.order_by('-created_at')[:4]:
        delta = now - a.created_at
        events.append({
            'text':  f'<strong>{a.posted_by.username}</strong> posted announcement "<em>{a.title[:40]}</em>"',
            'time':  _humanize(delta),
            'color': 'cyan',
            '_dt':   a.created_at,
        })

    # Materials uploaded
    for m in AcademicMaterial.objects.order_by('-uploaded_at')[:3]:
        delta = now - m.uploaded_at
        events.append({
            'text':  f'<strong>{m.uploaded_by.username}</strong> uploaded material "<em>{m.title[:40]}</em>"',
            'time':  _humanize(delta),
            'color': 'purple',
            '_dt':   m.uploaded_at,
        })

    # Videos uploaded
    for v in Video.objects.order_by('-uploaded_at')[:3]:
        delta = now - v.uploaded_at
        events.append({
            'text':  f'<strong>{v.uploaded_by.username}</strong> uploaded video "<em>{v.title[:40]}</em>"',
            'time':  _humanize(delta),
            'color': 'rose',
            '_dt':   v.uploaded_at,
        })

    # Assignment submissions
    for s in Submission.objects.select_related('student', 'assignment').order_by('-submitted_at')[:4]:
        delta = now - s.submitted_at
        events.append({
            'text':  f'<strong>{s.student.username}</strong> submitted "<em>{s.assignment.title[:35]}</em>"',
            'time':  _humanize(delta),
            'color': 'green',
            '_dt':   s.submitted_at,
        })

    # Questions asked
    for q in SQuestion.objects.select_related('author').order_by('-created_at')[:3]:
        delta = now - q.created_at
        events.append({
            'text':  f'<strong>{q.author.username}</strong> asked "<em>{q.title[:45]}</em>"',
            'time':  _humanize(delta),
            'color': 'amber',
            '_dt':   q.created_at,
        })

    # Quizzes created
    for qz in Quiz.objects.order_by('-created_at')[:2]:
        delta = now - qz.created_at
        events.append({
            'text':  f'Quiz "<em>{qz.title[:45]}</em>" created',
            'time':  _humanize(delta),
            'color': 'blue',
            '_dt':   qz.created_at,
        })

    # Sort all events newest-first and return the top `limit`
    events.sort(key=lambda e: e['_dt'], reverse=True)
    return events[:limit]


# ─────────────────────────────────────────────────────────────
# _humanize
#
# WHAT: Converts a timedelta into a short, human-readable string
#       for the activity feed timestamp.
# HOW:  Converts to total seconds and picks the appropriate unit:
#       seconds → "just now", minutes → "Xm ago", hours → "Xh ago",
#       days → "Xd ago".
# ─────────────────────────────────────────────────────────────
def _humanize(delta):
    s = int(delta.total_seconds())
    if s < 60:    return "just now"
    if s < 3600:  return f"{s // 60}m ago"
    if s < 86400: return f"{s // 3600}h ago"
    return f"{s // 86400}d ago"


# ─────────────────────────────────────────────────────────────
# _subject_content_stats
#
# WHAT: Builds a list of per-subject content totals for the bar
#       chart panel, with each entry's bar width as a percentage
#       of the subject with the most content.
# HOW:  Reads SUBJECT_CHOICES from AcademicMaterial (or falls back
#       to Quiz) to get the canonical list of subject codes and
#       display names. For each subject, counts materials + videos +
#       quizzes. Normalises totals against the maximum to produce a
#       0–100 percentage for the CSS bar width.
# WHY:  Deriving SUBJECT_CHOICES from a model rather than hardcoding
#       it here means adding a new subject to the model automatically
#       appears on the dashboard chart without touching this function.
# NOTE: max_total is floored to 1 to prevent ZeroDivisionError when
#       all subjects have zero content.
# ─────────────────────────────────────────────────────────────
def _subject_content_stats():
    try:
        subject_choices = AcademicMaterial.SUBJECT_CHOICES
    except AttributeError:
        try:
            subject_choices = Quiz.SUBJECT_CHOICES
        except AttributeError:
            subject_choices = []

    rows = []
    for i, (code, name) in enumerate(subject_choices):
        mat_count  = AcademicMaterial.objects.filter(subject=code).count()
        vid_count  = Video.objects.filter(subject=code).count()
        quiz_count = Quiz.objects.filter(subject=code).count()
        total      = mat_count + vid_count + quiz_count
        rows.append({'code': code, 'name': name, 'total': total,
                     'color': SUBJECT_COLORS[i % len(SUBJECT_COLORS)]})

    max_total = max((r['total'] for r in rows), default=1) or 1
    for r in rows:
        r['pct'] = round(r['total'] / max_total * 100)

    rows.sort(key=lambda x: x['total'], reverse=True)
    return rows


# ─────────────────────────────────────────────────────────────
# admin_dashboard
#
# WHAT: Main dashboard view — aggregates all KPIs, chart data, and
#       table data from across the project into a single template
#       context.
# HOW:  Grouped into five sections:
#         1. KPI stats — counts and rates for each major feature area
#         2. Sparkline — SVG point string for the student growth mini-graph
#         3. Subject bars — per-subject content breakdown for the chart
#         4. Activity feed — merged cross-app recent events
#         5. Tables — recent submissions, open questions, and due-soon
#            assignments (with urgency labels computed by _countdown_label)
# WHY:  Doing all data gathering here rather than in the template
#       keeps the template free of business logic and makes it easy
#       to see at a glance what the dashboard displays.
# NOTE: @user_passes_test(is_admin) blocks non-staff users and
#       redirects them to the login page before this function runs.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def admin_dashboard(request):
    now        = timezone.now()
    today      = now.date()
    week_ago   = now - timedelta(days=7)
    week_start = today - timedelta(days=today.weekday())

    # ── 1. KPI Stats ─────────────────────────────────────────
    total_students          = User.objects.filter(is_staff=False).count()
    new_students_week       = User.objects.filter(is_staff=False, date_joined__gte=week_ago).count()
    total_announcements     = Announcement.objects.count()
    announcements_this_week = Announcement.objects.filter(created_at__gte=week_ago).count()
    total_materials         = AcademicMaterial.objects.count()
    materials_this_week     = AcademicMaterial.objects.filter(uploaded_at__gte=week_ago).count()
    total_videos            = Video.objects.count()
    total_quizzes           = Quiz.objects.count()
    total_questions         = Question.objects.count()   # quiz questions (not student questions)
    total_assignments       = Assignment.objects.count()
    overdue_assignments     = Assignment.objects.filter(due_date__lt=now).count()
    total_submissions       = Submission.objects.count()
    ungraded_submissions    = Submission.objects.filter(grade__isnull=True).count()
    today_attendance        = Attendance.objects.filter(date=today).count()
    unanswered_questions    = SQuestion.objects.filter(answers__isnull=True).count()

    # WHAT: Attendance rate for the current calendar week — the percentage
    #       of distinct students who attended at least one session.
    # HOW:  .values('user').distinct() counts each student at most once,
    #       regardless of how many sessions they attended this week.
    # WHY:  Counting raw attendance rows would over-count students who
    #       attended multiple days.
    week_attendance = Attendance.objects.filter(date__gte=week_start).values('user').distinct().count()
    attendance_rate = round(week_attendance / total_students * 100) if total_students else 0

    # WHAT: Total size of all uploaded video files, formatted as GB/MB/KB.
    # HOW:  Sums file.size (bytes) across all Video objects that have a file.
    #       Wrapped in try/except because accessing .size on a missing or
    #       deleted file raises an exception — "—" is shown as a safe fallback.
    try:
        videos      = Video.objects.all()
        total_bytes = sum(v.file.size for v in videos if v.file)
        if total_bytes >= 1_073_741_824:
            total_video_size = f"{total_bytes / 1_073_741_824:.1f} GB"
        elif total_bytes >= 1_048_576:
            total_video_size = f"{total_bytes / 1_048_576:.0f} MB"
        else:
            total_video_size = f"{total_bytes / 1024:.0f} KB"
    except Exception:
        total_video_size = "—"

    # ── 2. Sparkline ─────────────────────────────────────────
    student_sparkline = _sparkline_points(
        User.objects.filter(is_staff=False), days=7
    )

    # ── 3. Subject content bars ───────────────────────────────
    subject_content_stats = _subject_content_stats()

    # ── 4. Recent activity feed ───────────────────────────────
    recent_activity = _recent_activity(limit=18)

    # ── 5. Tables ────────────────────────────────────────────

    # Five most recent assignment submissions
    recent_submissions = Submission.objects.select_related(
        'student', 'assignment'
    ).order_by('-submitted_at')[:5]

    # WHAT: Five questions ordered so unanswered ones appear first,
    #       then by most recently asked.
    # HOW:  annotate(answer_count=Count('answers')) adds a per-question
    #       reply count. Sorting by answer_count ascending puts
    #       unanswered (0) questions at the top.
    open_questions = SQuestion.objects.select_related('author').annotate(
        answer_count=Count('answers')
    ).order_by('answer_count', '-created_at')[:5]

    # WHAT: Assignments due within the next 7 days (upcoming) plus any
    #       already overdue, each with a human-readable countdown label
    #       and a CSS urgency class.
    # HOW:  Overdue items are prepended to the list so they appear first,
    #       then the combined list is capped at 6.
    upcoming = Assignment.objects.filter(
        due_date__gte=now,
        due_date__lte=now + timedelta(days=7)
    ).order_by('due_date')[:5]

    due_soon = []
    for a in upcoming:
        label, cls = _countdown_label(a.due_date)
        due_soon.append({
            'title':             a.title,
            'get_subject_display': a.get_subject_display(),
            'countdown':         label,
            'urgency_class':     cls,
        })

    # Prepend overdue assignments so they always appear at the top
    for a in Assignment.objects.filter(due_date__lt=now).order_by('-due_date')[:3]:
        due_soon.insert(0, {
            'title':             a.title,
            'get_subject_display': a.get_subject_display(),
            'countdown':         'Overdue',
            'urgency_class':     'urgent',
        })

    due_soon = due_soon[:6]

    return render(request, 'adminpanel/admin_dashboard.html', {
        # KPIs
        'total_students':           total_students,
        'new_students_week':        new_students_week,
        'total_announcements':      total_announcements,
        'announcements_this_week':  announcements_this_week,
        'total_materials':          total_materials,
        'materials_this_week':      materials_this_week,
        'total_videos':             total_videos,
        'total_video_size':         total_video_size,
        'total_quizzes':            total_quizzes,
        'total_questions':          total_questions,
        'total_assignments':        total_assignments,
        'overdue_assignments':      overdue_assignments,
        'total_submissions':        total_submissions,
        'ungraded_submissions':     ungraded_submissions,
        'today_attendance':         today_attendance,
        'attendance_rate':          attendance_rate,
        'unanswered_questions':     unanswered_questions,
        # Charts
        'student_sparkline':        student_sparkline,
        'subject_content_stats':    subject_content_stats,
        # Feed
        'recent_activity':          recent_activity,
        # Tables
        'recent_submissions':       recent_submissions,
        'open_questions':           open_questions,
        'due_soon':                 due_soon,
    })

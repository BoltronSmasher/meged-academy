# adminassignments/views.py
#
# WHAT: Six views covering the full admin assignment workflow —
#       list (grouped by month), create, edit, delete, view
#       submissions, and grade a submission.
# HOW:  Assignment/Submission both live in the assignments app
#       (the student-facing one); this app only adds the admin-
#       side views and form on top of those same models.

from itertools import groupby

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import user_passes_test
from django.contrib import messages
from django.core.paginator import Paginator
from django.utils import timezone
from django.db.models import Q, Count
from datetime import timedelta, datetime

from assignments.models import Assignment, Submission
from .forms import AssignmentAdminForm
from notifications.utils import notify_all_students


def is_admin(user):
    """Gate used by every view below — staff only, no anonymous access."""
    return user.is_authenticated and user.is_staff


# ─────────────────────────────────────────────────────────────
#  LIST  (month-grouped + paginated)
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def admin_assignment_list(request):
    search           = request.GET.get('search', '').strip()
    selected_subject = request.GET.get('subject', '')
    selected_status  = request.GET.get('status', '')
    date_filter      = request.GET.get('date_filter', '')
    start_date       = request.GET.get('start_date', '')
    end_date         = request.GET.get('end_date', '')

    now = timezone.now()

    # annotate(submission_count=...) avoids one extra query per
    # assignment row when the table displays how many submissions
    # each one has.
    qs = Assignment.objects.annotate(
        submission_count=Count('submission')
    ).order_by('-created_at')

    if search:
        qs = qs.filter(
            Q(title__icontains=search) | Q(description__icontains=search)
        )

    if selected_subject:
        qs = qs.filter(subject=selected_subject)

    if selected_status == 'active':
        qs = qs.filter(due_date__gte=now)
    elif selected_status == 'overdue':
        qs = qs.filter(due_date__lt=now)

    if date_filter == '7_days':
        qs = qs.filter(created_at__gte=now - timedelta(days=7))
    elif date_filter == '30_days':
        qs = qs.filter(created_at__gte=now - timedelta(days=30))
    elif date_filter == 'custom':
        if start_date:
            try:
                qs = qs.filter(
                    created_at__date__gte=datetime.strptime(start_date, '%Y-%m-%d').date()
                )
            except ValueError:
                pass
        if end_date:
            try:
                qs = qs.filter(
                    created_at__date__lte=datetime.strptime(end_date, '%Y-%m-%d').date()
                )
            except ValueError:
                pass

    paginator = Paginator(qs, 20)
    page_obj  = paginator.get_page(request.GET.get('page'))

    # WHAT: Groups the current page's items by "Month Year" so the
    #       table can show a divider row per month.
    # WHY:  Grouping happens after pagination, not before — grouping
    #       the full queryset would mean a "page" could split a
    #       month's assignments across two pages in a confusing way.
    #       Grouping only within the already-paginated 20 keeps each
    #       page self-contained and the month dividers meaningful.
    month_groups = []
    for label, items in groupby(
        page_obj.object_list,
        key=lambda a: a.created_at.strftime('%B %Y')
    ):
        month_groups.append({'label': label, 'items': list(items)})

    # Stats strip — calculated across every assignment, not just
    # the filtered/paginated set, so the numbers stay stable as the
    # admin changes filters.
    all_qs            = Assignment.objects.all()
    total_count       = all_qs.count()
    active_count      = all_qs.filter(due_date__gte=now).count()
    overdue_count     = all_qs.filter(due_date__lt=now).count()
    total_submissions = Submission.objects.count()

    return render(request, 'adminassignments/assignment_list_admin.html', {
        'month_groups':      month_groups,
        'page_obj':          page_obj,
        'subject_choices':   Assignment.SUBJECT_CHOICES,
        'search_query':      search,
        'selected_subject':  selected_subject,
        'selected_status':   selected_status,
        'date_filter':       date_filter,
        'start_date':        start_date,
        'end_date':          end_date,
        'now':               now,
        'total_count':       total_count,
        'active_count':      active_count,
        'overdue_count':     overdue_count,
        'total_submissions': total_submissions,
    })


# ─────────────────────────────────────────────────────────────
#  CREATE
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def admin_assignment_create(request):
    if request.method == 'POST':
        form = AssignmentAdminForm(request.POST, request.FILES)
        if form.is_valid():
            assignment           = form.save(commit=False)
            assignment.posted_by = request.user
            assignment.save()
            notify_all_students(
                notif_type='assignment',
                message=f'📝 New assignment: "{assignment.title}" ({assignment.get_subject_display()})',
                link=f'/assignments/{assignment.pk}/',
                exclude_user=request.user,
            )
            messages.success(request, f"Assignment '{assignment.title}' created successfully.")
            return redirect('adminassignments:assignment_list_admin')
    else:
        form = AssignmentAdminForm()
    return render(request, 'adminassignments/create_assignment.html', {'form': form})


# ─────────────────────────────────────────────────────────────
#  EDIT
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def admin_assignment_edit(request, pk):
    assignment = get_object_or_404(Assignment, pk=pk)
    if request.method == 'POST':
        form = AssignmentAdminForm(request.POST, request.FILES, instance=assignment)
        if form.is_valid():
            form.save()
            messages.success(request, f"Assignment '{assignment.title}' updated.")
            return redirect('adminassignments:assignment_list_admin')
    else:
        form = AssignmentAdminForm(instance=assignment)
    return render(request, 'adminassignments/edit_assignment.html', {
        'form': form, 'assignment': assignment
    })


# ─────────────────────────────────────────────────────────────
#  DELETE
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def admin_assignment_delete(request, pk):
    assignment = get_object_or_404(Assignment, pk=pk)
    if request.method == 'POST':
        title = assignment.title
        assignment.delete()
        messages.success(request, f"Assignment '{title}' deleted.")
        return redirect('adminassignments:assignment_list_admin')
    return render(request, 'adminassignments/assignment_confirm_delete.html', {
        'assignment': assignment
    })


# ─────────────────────────────────────────────────────────────
#  SUBMISSIONS
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def admin_assignment_submissions(request, pk):
    assignment    = get_object_or_404(Assignment, pk=pk)
    student_query = request.GET.get('student', '').strip()
    grade_status  = request.GET.get('grade_status', '')

    submissions = Submission.objects.filter(
        assignment=assignment
    ).order_by('-submitted_at')

    if student_query:
        submissions = submissions.filter(
            Q(student__username__icontains=student_query) |
            Q(student__first_name__icontains=student_query) |
            Q(student__last_name__icontains=student_query)
        )

    if grade_status == 'graded':
        submissions = submissions.exclude(grade__isnull=True)
    elif grade_status == 'ungraded':
        submissions = submissions.filter(grade__isnull=True)

    # Counted separately from the filtered `submissions` above —
    # the "Graded" stat in the header should reflect the whole
    # assignment, not just whatever the student/grade filters
    # currently narrow the table down to.
    graded_count = Submission.objects.filter(
        assignment=assignment
    ).exclude(grade__isnull=True).count()

    return render(request, 'adminassignments/assignment_submissions.html', {
        'assignment':    assignment,
        'submissions':   submissions,
        'student_query': student_query,
        'grade_status':  grade_status,
        'graded_count':  graded_count,
    })


# ─────────────────────────────────────────────────────────────
#  GRADE
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def admin_submission_grade(request, pk):
    submission = get_object_or_404(Submission, pk=pk)

    if request.method == 'POST':
        grade    = request.POST.get('grade')
        feedback = request.POST.get('feedback', '')
        try:
            grade_val = int(grade)
            if 0 <= grade_val <= 100:
                submission.grade    = grade_val
                submission.feedback = feedback
                submission.save()
                messages.success(
                    request,
                    f"Graded {submission.student.username}'s submission: {grade_val}/100"
                )
                return redirect(
                    'adminassignments:assignment_submissions',
                    pk=submission.assignment.pk
                )
            else:
                messages.error(request, 'Grade must be between 0 and 100.')
        except (TypeError, ValueError):
            messages.error(request, 'Invalid grade. Please enter a number 0–100.')

    return render(request, 'adminassignments/submission_grade.html', {
        'submission': submission
    })

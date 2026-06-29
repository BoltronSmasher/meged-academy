# assignments/views.py
#
# WHAT: Five view functions covering the full assignment workflow.
# HOW:  assignment_list     — main page, filters/sorts/groups assignments by subject
#       assignment_detail   — full page for a single assignment + submission status
#       assignment_submit   — the form a student uses to submit/edit their answer
#       assignment_view     — opens an assignment's file in the browser (PDF only)
#       assignment_download — forces a Save-As download of an assignment's file

import mimetypes
import os
from datetime import timedelta, datetime

from django.shortcuts import render, redirect, get_object_or_404
from django.http import FileResponse, Http404
from django.db.models import Q
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.core.paginator import Paginator

from .models import Assignment, Submission
from .forms import SubmissionForm


# ─────────────────────────────────────────────────────────────
# assignment_list
#
# WHAT: Builds the filtered, sorted, paginated list of assignments
#       shown on the main page, grouped by subject with each
#       subject group paginated independently.
# HOW:  Reads filters from the URL, narrows the queryset, computes
#       each assignment's overdue/due-soon status, then splits the
#       results into one paginated group per subject.
# WHY:  Grouping by subject (rather than one flat list) matches how
#       the page displays assignments — as collapsible sections per
#       subject — so each subject's pagination must be tracked
#       separately rather than sharing one page number for everything.
# ─────────────────────────────────────────────────────────────
@login_required
def assignment_list(request):
    subject       = request.GET.get('subject', 'all').strip()
    search        = request.GET.get('search', '').strip()
    instructor    = request.GET.get('instructor', '').strip()
    sort          = request.GET.get('sort', 'newest').strip()
    date_filter   = request.GET.get('date_filter', '').strip()
    date_from_str = request.GET.get('date_from', '').strip()
    date_to_str   = request.GET.get('date_to', '').strip()

    # NOTE: select_related('posted_by') fetches the posting
    # instructor's data in the same database query as the
    # assignments themselves, rather than running one extra query
    # per assignment when the template displays posted_by.username.
    assignments = Assignment.objects.select_related('posted_by').all()

    if subject and subject != 'all':
        assignments = assignments.filter(subject=subject)
    if search:
        assignments = assignments.filter(
            Q(title__icontains=search) | Q(description__icontains=search)
        )
    if instructor:
        assignments = assignments.filter(
            Q(posted_by__username__icontains=instructor) |
            Q(posted_by__first_name__icontains=instructor) |
            Q(posted_by__last_name__icontains=instructor)
        )

    now = timezone.now()
    if date_filter == '7_days':
        assignments = assignments.filter(created_at__gte=now - timedelta(days=7))
    elif date_filter == '30_days':
        assignments = assignments.filter(created_at__gte=now - timedelta(days=30))
    elif date_filter == 'custom':
        # WHY: Wrapped in try/except because a manually edited URL
        # could contain a date string that isn't valid (e.g. wrong
        # format or random text). An invalid value is skipped
        # rather than crashing the whole page.
        if date_from_str:
            try:
                assignments = assignments.filter(
                    created_at__date__gte=datetime.strptime(date_from_str, '%Y-%m-%d').date()
                )
            except ValueError:
                pass
        if date_to_str:
            try:
                assignments = assignments.filter(
                    created_at__date__lte=datetime.strptime(date_to_str, '%Y-%m-%d').date()
                )
            except ValueError:
                pass

    # WHAT: Converts the queryset to a sorted Python list.
    # WHY:  The loop just below adds is_overdue/is_due_soon as
    #       extra attributes on each assignment object. That only
    #       works on a real list of objects in memory — a Django
    #       queryset is lazy and doesn't hold onto custom attributes
    #       added this way.
    sort_map = {'oldest': 'created_at', 'due': 'due_date', 'newest': '-created_at'}
    assignments = list(assignments.order_by(sort_map.get(sort, '-created_at')))

    for a in assignments:
        diff          = a.due_date_aware - now
        a.is_overdue  = diff.total_seconds() < 0
        a.is_due_soon = 0 <= diff.total_seconds() < 86400

    # WHAT: The set of assignment IDs this student has already
    #       submitted something for.
    # WHY:  A set gives an instant "is this ID in here?" check
    #       (used in the template as {% if a.pk in submitted_ids %})
    #       without querying the database again for every single
    #       assignment card.
    submitted_ids = set(
        Submission.objects.filter(student=request.user)
                          .values_list('assignment_id', flat=True)
    )

    # WHAT: Stats shown at the top of the page (Total/Submitted/
    #       Pending/Overdue), calculated across ALL assignments —
    #       not just the ones matching the current filters.
    all_qs          = Assignment.objects.all()
    total_count     = all_qs.count()
    submitted_count = Submission.objects.filter(
        student=request.user).values('assignment').distinct().count()
    pending_count  = total_count - submitted_count
    overdue_count  = sum(
        1 for a in all_qs
        if a.due_date_aware < now and a.pk not in submitted_ids
    )

    # WHAT: Builds one paginated group of assignments per subject.
    # HOW:  Each subject gets its own page number in the URL (e.g.
    #       page_Math=2, page_Eng=1) using a unique page_param per
    #       subject, and its own qs_prefix carrying every OTHER
    #       filter/page value so switching pages in one subject
    #       doesn't reset the page number of any other subject.
    grouped_data    = {}
    has_any_results = False
    base_q          = request.GET.copy()

    for key, label in Assignment.SUBJECT_CHOICES:
        group_items = [a for a in assignments if a.subject == key]
        if group_items:
            has_any_results = True
        page_param = f'page_{key}'
        page_obj   = Paginator(group_items, 6).get_page(request.GET.get(page_param))
        q          = base_q.copy()
        q.pop(page_param, None)
        grouped_data[key] = {
            'label':      label,
            'page_obj':   page_obj,
            'page_param': page_param,
            'has_items':  bool(group_items),
            'qs_prefix':  q.urlencode(),
        }

    return render(request, 'assignments/assignment_list.html', {
        'grouped_data': grouped_data, 'has_any_results': has_any_results,
        'subjects': Assignment.SUBJECT_CHOICES, 'selected_subject': subject,
        'selected_instructor': instructor, 'search_query': search,
        'sort_order': sort, 'date_filter': date_filter,
        'date_from': date_from_str, 'date_to': date_to_str,
        'submitted_ids': submitted_ids, 'total_count': total_count,
        'submitted_count': submitted_count, 'pending_count': pending_count,
        'overdue_count': overdue_count,
    })


# ─────────────────────────────────────────────────────────────
# assignment_detail
#
# WHAT: Loads one assignment plus this student's submission (if
#       any), and works out whether they're still allowed to submit.
# HOW:  can_submit is True only if the deadline hasn't passed AND
#       (there's no submission yet, OR the existing one hasn't
#       been graded).
# WHY:  Once a submission has been graded, it's locked — students
#       shouldn't be able to edit an answer after it's been marked.
# ─────────────────────────────────────────────────────────────
@login_required
def assignment_detail(request, pk):
    assignment = get_object_or_404(Assignment, pk=pk)
    submission = Submission.objects.filter(student=request.user, assignment=assignment).first()
    now        = timezone.now()
    can_submit = (now < assignment.due_date_aware) and (
        not submission or submission.grade is None)
    is_overdue = now >= assignment.due_date_aware
    return render(request, 'assignments/assignment_detail.html', {
        'assignment': assignment, 'submission': submission,
        'can_submit': can_submit, 'is_overdue': is_overdue,
    })


# ─────────────────────────────────────────────────────────────
# assignment_submit
#
# WHAT: Displays and processes the submission form for one
#       assignment — used for both a first submission and editing
#       an existing one.
# HOW:  On GET, shows an empty (or pre-filled) form. On POST,
#       validates the form (file type, deadline, grading lock,
#       file-or-text requirement — see forms.py) and saves it.
# WHY:  instance=existing means that if the student already has a
#       submission, saving the form UPDATES that same row instead
#       of creating a second, duplicate submission for the same
#       assignment.
# ─────────────────────────────────────────────────────────────
@login_required
def assignment_submit(request, pk):
    assignment = get_object_or_404(Assignment, pk=pk)
    existing   = Submission.objects.filter(
        student=request.user, assignment=assignment).first()
    if request.method == 'POST':
        form = SubmissionForm(
            request.POST, request.FILES,
            assignment=assignment, existing_submission=existing, instance=existing
        )
        if form.is_valid():
            sub = form.save(commit=False)
            sub.student = request.user
            sub.assignment = assignment
            sub.save()
            messages.success(request, 'Assignment submitted successfully.')
            return redirect('assignments:assignment_detail', pk=pk)
    else:
        form = SubmissionForm(assignment=assignment, existing_submission=existing, instance=existing)
    return render(request, 'assignments/assignment_submit.html', {
        'assignment': assignment, 'form': form, 'existing_submission': existing,
    })


# ─────────────────────────────────────────────────────────────
# assignment_view
#
# WHAT: Opens an assignment's attached file directly in the
#       browser tab (used for the "View File" button — PDFs only).
# WHY:  FileResponse defaults to forcing a download. Setting
#       Content-Disposition to "inline" instead tells the browser
#       to display the file rather than prompting Save As — this
#       only works reliably for file types the browser can render,
#       which is why the "View" button only appears for PDFs in
#       the templates.
# ─────────────────────────────────────────────────────────────
@login_required
def assignment_view(request, pk):
    """
    FIX: Serves the file INLINE (opens in browser tab) instead of
    forcing a download. The original code used FileResponse(as_attachment=True)
    which triggers Save As regardless of file type.
    """
    assignment = get_object_or_404(Assignment, pk=pk)
    if not assignment.file:
        raise Http404
    mime_type, _ = mimetypes.guess_type(assignment.file.path)
    content_type = mime_type or 'application/octet-stream'
    filename     = os.path.basename(assignment.file.path)
    response     = FileResponse(open(assignment.file.path, 'rb'), content_type=content_type)
    response['Content-Disposition'] = f'inline; filename="{filename}"'
    return response


# ─────────────────────────────────────────────────────────────
# assignment_download
#
# WHAT: Forces a Save-As download of an assignment's file.
# WHY:  Kept as a separate, simpler view from assignment_view so
#       students always have a guaranteed way to download any file
#       type (Word, Excel, PowerPoint) even though those types
#       can't be opened inline in the browser.
# ─────────────────────────────────────────────────────────────
@login_required
def assignment_download(request, pk):
    """Forces a Save-As download — distinct from the View button."""
    assignment = get_object_or_404(Assignment, pk=pk)
    if not assignment.file:
        raise Http404
    return FileResponse(
        open(assignment.file.path, 'rb'),
        as_attachment=True,
        filename=os.path.basename(assignment.file.path)
    )

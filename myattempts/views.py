# myattempts/views.py
#
# WHAT: One view — my_attempts — showing the logged-in student's
#       own quiz attempt history, with filtering, sorting, and
#       summary stats.

from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.utils import timezone
from datetime import timedelta, datetime

from quiz.models import QuizAttempt, Quiz


# ─────────────────────────────────────────────────────────────
# my_attempts
#
# WHAT: Builds the filtered, sorted, paginated list of this
#       student's quiz attempts, plus summary stats (total
#       attempts, best score, average score, distinct quizzes tried).
# HOW:  select_related('quiz') fetches each attempt's related Quiz
#       row in the same database query, avoiding one extra query
#       per attempt when the template displays attempt.quiz.title
#       and attempt.quiz.get_subject_display.
# WHY:  filter(user=request.user) appears on every query in this
#       view — a student can only ever see their own attempts, never
#       another student's.
# ─────────────────────────────────────────────────────────────
@login_required
def my_attempts(request):
    subject     = request.GET.get('subject', 'all')
    search      = request.GET.get('search', '').strip()
    sort        = request.GET.get('sort', 'newest')
    date_filter = request.GET.get('date_filter', '')
    date_from   = request.GET.get('date_from', '').strip()
    date_to     = request.GET.get('date_to', '').strip()
    page        = request.GET.get('page', 1)

    attempts = QuizAttempt.objects.select_related('quiz').filter(user=request.user)

    if subject != 'all':
        attempts = attempts.filter(quiz__subject=subject)

    if search:
        attempts = attempts.filter(quiz__title__icontains=search)

    # ── Date range filter ──
    # WHY: Wrapped in try/except because a manually edited URL
    # could contain an invalid date string — a bad value is
    # skipped rather than crashing the page.
    now = timezone.now()
    if date_filter == '7_days':
        attempts = attempts.filter(attempted_at__gte=now - timedelta(days=7))
    elif date_filter == '30_days':
        attempts = attempts.filter(attempted_at__gte=now - timedelta(days=30))
    elif date_filter == 'custom':
        if date_from:
            try:
                attempts = attempts.filter(
                    attempted_at__date__gte=datetime.strptime(date_from, '%Y-%m-%d').date()
                )
            except ValueError:
                pass
        if date_to:
            try:
                attempts = attempts.filter(
                    attempted_at__date__lte=datetime.strptime(date_to, '%Y-%m-%d').date()
                )
            except ValueError:
                pass

    # ── Sort ── (highest/lowest kept; newest is default)
    # WHY: Both score-based sorts include "-attempted_at" as a
    # second sort key, so attempts with the exact same score still
    # come out in a consistent, predictable order (most recent
    # first) rather than in arbitrary database order.
    if sort == 'highest':
        attempts = attempts.order_by('-score', '-attempted_at')
    elif sort == 'lowest':
        attempts = attempts.order_by('score', '-attempted_at')
    else:
        attempts = attempts.order_by('-attempted_at')

    # ── Stats (all user attempts, unfiltered) ──
    # WHAT: A second, completely separate query for the four summary
    #       numbers at the top of the page.
    # WHY:  These stats deliberately ignore the active filters —
    #       "Best Score" should always mean the student's best score
    #       ever, not just their best score within whatever subject
    #       or date range happens to currently be filtered.
    all_attempts   = QuizAttempt.objects.filter(user=request.user)
    total_attempts = all_attempts.count()
    scores         = list(all_attempts.values_list('score', flat=True))
    best_score     = max(scores) if scores else 0
    avg_score      = round(sum(scores) / len(scores)) if scores else 0
    quizzes_taken  = all_attempts.values('quiz').distinct().count()

    paginator = Paginator(attempts, 10)
    page_obj  = paginator.get_page(page)

    return render(request, 'myattempts/my_attempts.html', {
        'page_obj':        page_obj,
        'subjects':        Quiz.SUBJECT_CHOICES,
        'selected_subject': subject,
        'search_query':    search,
        'sort_order':      sort,
        'date_filter':     date_filter,
        'date_from':       date_from,
        'date_to':         date_to,
        # stats
        'total_attempts':  total_attempts,
        'best_score':      best_score,
        'avg_score':       avg_score,
        'quizzes_taken':   quizzes_taken,
    })

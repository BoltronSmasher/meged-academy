# quiz/views.py
#
# WHAT: Four view functions covering the full quiz-taking workflow.
# HOW:  quiz_list   — main page, filters/groups quizzes by subject, shows lock status
#       quiz_detail — one quiz's info page, with the Start/Retake action
#       take_quiz   — the actual quiz form, and grading on submit
#       quiz_result — the score/breakdown page after submitting

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.utils import timezone
from datetime import timedelta, datetime
from django.core.paginator import Paginator

from .models import Quiz, QuizAttempt, AttemptAnswer
from videos.models import VideoView

BEST_SCORE_THRESHOLD = 90
PER_SUBJECT = 6   # quiz cards per subject page


def _is_locked(quiz, user):
    # WHAT: Decides whether a quiz is locked for a given student.
    # HOW:  A quiz is locked only if it both requires a video AND
    #       has a video actually set (require_video_to_unlock=True
    #       AND required_video is not None). If either condition is
    #       missing, the quiz is never locked. Otherwise, it stays
    #       locked until a VideoView record shows that student has
    #       fully watched that specific video.
    # WHY:  This is a private helper (leading underscore) used by
    #       both quiz_list and quiz_detail, so the locking rule is
    #       defined in exactly one place rather than duplicated
    #       across two views.
    if not (quiz.require_video_to_unlock and quiz.required_video):
        return False
    vv = VideoView.objects.filter(user=user, video=quiz.required_video).first()
    return not (vv and vv.fully_watched)


# ─────────────────────────────────────────────────────────────
# quiz_list
#
# WHAT: Builds the filtered list of all quizzes, grouped by
#       subject with each subject group paginated independently —
#       same overall pattern as assignment_list in the assignments
#       app and material_list in the materials app.
# HOW:  Every quiz's lock status is calculated once here via
#       _is_locked(), then carried along inside subject_map as
#       {'quiz': quiz, 'is_locked': locked} — so the template never
#       needs to recalculate locking itself.
# ─────────────────────────────────────────────────────────────
@login_required
def quiz_list(request):
    search      = request.GET.get('search', '').strip()
    subject     = request.GET.get('subject', 'all')
    instructor  = request.GET.get('instructor', '').strip()
    category    = request.GET.get('category', '').strip()
    date_filter = request.GET.get('date_filter', '')
    date_from   = request.GET.get('date_from', '').strip()
    date_to     = request.GET.get('date_to', '').strip()

    quizzes = Quiz.objects.all().order_by('-created_at')

    if subject and subject != 'all':
        quizzes = quizzes.filter(subject=subject)
    if search:
        quizzes = quizzes.filter(Q(title__icontains=search) | Q(description__icontains=search))
    if instructor:
        # WHY: Wrapped in try/except as a defensive safety net —
        # if created_by were ever missing or misconfigured on some
        # quizzes, filtering on it wouldn't crash the whole page.
        try:
            quizzes = quizzes.filter(
                Q(created_by__username__icontains=instructor) |
                Q(created_by__first_name__icontains=instructor) |
                Q(created_by__last_name__icontains=instructor)
            )
        except Exception:
            pass
    if category:
        try:
            quizzes = quizzes.filter(category=category)
        except Exception:
            pass

    # WHY: Wrapped in try/except because a manually edited URL
    # could contain an invalid date string — a bad value is
    # skipped rather than crashing the page.
    now = timezone.now()
    if date_filter == '7_days':
        quizzes = quizzes.filter(created_at__gte=now - timedelta(days=7))
    elif date_filter == '30_days':
        quizzes = quizzes.filter(created_at__gte=now - timedelta(days=30))
    elif date_filter == 'custom':
        if date_from:
            try:
                quizzes = quizzes.filter(
                    created_at__date__gte=datetime.strptime(date_from, '%Y-%m-%d').date()
                )
            except ValueError:
                pass
        if date_to:
            try:
                quizzes = quizzes.filter(
                    created_at__date__lte=datetime.strptime(date_to, '%Y-%m-%d').date()
                )
            except ValueError:
                pass

    # ── Group by subject with per-subject pagination ──
    # WHAT: Groups the filtered quizzes by their subject's display
    #       name, calculating lock status for each quiz along the way.
    subject_map = {}   # display_name → list of {quiz, is_locked}
    unlocked_count = 0

    for quiz in quizzes:
        locked = _is_locked(quiz, request.user)
        if not locked:
            unlocked_count += 1
        label = quiz.get_subject_display()
        subject_map.setdefault(label, []).append({'quiz': quiz, 'is_locked': locked})

    # WHAT: Paginates each subject group independently, same
    #       qs_prefix pattern used in the assignments and materials apps.
    # HOW:  safe_key strips spaces and slashes from the subject's
    #       display name (e.g. "English Language" → "English_Language")
    #       so it can be safely used as part of a URL query
    #       parameter name (qp_English_Language).
    base_q = request.GET.copy()
    grouped_quizzes = {}

    for label, items in subject_map.items():
        safe_key   = label.replace(' ', '_').replace('/', '_')
        page_param = f'qp_{safe_key}'
        paginator  = Paginator(items, PER_SUBJECT)
        page_obj   = paginator.get_page(request.GET.get(page_param, 1))

        q = base_q.copy()
        q.pop(page_param, None)

        grouped_quizzes[label] = {
            'items':      page_obj,
            'page_obj':   page_obj,
            'page_param': page_param,
            'qs_prefix':  q.urlencode(),
        }

    return render(request, 'quiz/quiz_list.html', {
        'grouped_quizzes':     grouped_quizzes,
        'subjects':            Quiz.SUBJECT_CHOICES,
        'selected_subject':    subject,
        'search_query':        search,
        'selected_instructor': instructor,
        'selected_category':   category,
        'date_filter':         date_filter,
        'date_from':           date_from,
        'date_to':             date_to,
        'total_quizzes':       Quiz.objects.count(),
        'my_attempts_count':   QuizAttempt.objects.filter(user=request.user).count(),
        'unlocked_count':      unlocked_count,
    })


# ─────────────────────────────────────────────────────────────
# quiz_detail
#
# WHAT: Shows one quiz's info page — description, rules, attempts
#       used so far, and the Start/Retake/Locked action.
# ─────────────────────────────────────────────────────────────
@login_required
def quiz_detail(request, quiz_id):
    quiz          = get_object_or_404(Quiz, id=quiz_id)
    is_locked     = _is_locked(quiz, request.user)
    attempt_count = QuizAttempt.objects.filter(user=request.user, quiz=quiz).count()
    return render(request, 'quiz/quiz_detail.html', {
        'quiz': quiz, 'is_locked': is_locked, 'attempt_count': attempt_count,
    })


# ─────────────────────────────────────────────────────────────
# take_quiz
#
# WHAT: Displays the quiz form (GET) and grades the submission (POST).
# HOW:  Before showing the quiz, two checks run: the attempt limit
#       (redirects to the most recent result if exceeded) and the
#       video-unlock requirement (redirects to the video if not
#       yet watched). Only once both pass does the actual quiz form render.
# ─────────────────────────────────────────────────────────────
@login_required
def take_quiz(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id)

    attempt_count = QuizAttempt.objects.filter(user=request.user, quiz=quiz).count()
    if quiz.max_attempts and attempt_count >= quiz.max_attempts:
        messages.error(request, 'You have reached the maximum number of attempts.')
        last = QuizAttempt.objects.filter(user=request.user, quiz=quiz).last()
        return redirect('quiz:quiz_result', quiz_id=quiz.id, attempt_id=last.id)

    if quiz.required_video and quiz.require_video_to_unlock:
        vv = VideoView.objects.filter(user=request.user, video=quiz.required_video).first()
        if not (vv and vv.fully_watched):
            messages.warning(request, f'Watch "{quiz.required_video.title}" before attempting this quiz.')
            return redirect('video_detail', pk=quiz.required_video.id)

    questions = quiz.questions.all()

    if request.method == 'POST':
        # WHAT: Grades the submission — creates the QuizAttempt
        #       first (with placeholder 0s), then one AttemptAnswer
        #       per question, then updates the attempt with the
        #       final correct count and score.
        # HOW:  request.POST.get(f'q{q.id}') reads the radio button
        #       value the student selected for each specific
        #       question, matching the name="q{{ q.id }}" attribute
        #       set on each radio input in take_quiz.html.
        total = questions.count(); correct = 0
        attempt = QuizAttempt.objects.create(
            user=request.user, quiz=quiz, correct=0, total=total, score=0
        )
        for q in questions:
            sid    = request.POST.get(f'q{q.id}')
            choice = q.choices.filter(id=sid).first() if sid else None
            AttemptAnswer.objects.create(attempt=attempt, question=q, selected_choice=choice)
            if choice and choice.is_correct:
                correct += 1

        score = int((correct / total) * 100) if total else 0
        attempt.correct = correct; attempt.score = score; attempt.save()

        # WHAT: Recalculates which attempt (if any) is this
        #       student's "best" for this specific quiz.
        # HOW:  Every existing attempt for this user+quiz is reset
        #       to is_best=False first, then the highest-scoring
        #       qualifying attempt (score >= BEST_SCORE_THRESHOLD)
        #       is found and flagged. If no attempt meets the
        #       threshold, none are marked best — having a "best"
        #       attempt at all is conditional on reaching 90%, not
        #       just on being the highest score the student has gotten.
        QuizAttempt.objects.filter(user=request.user, quiz=quiz).update(is_best=False)
        if total > 0:
            best = QuizAttempt.objects.filter(
                user=request.user, quiz=quiz, score__gte=BEST_SCORE_THRESHOLD
            ).order_by('-score', '-attempted_at').first()
            if best:
                best.is_best = True; best.save()

        return redirect('quiz:quiz_result', quiz_id=quiz.id, attempt_id=attempt.id)

    return render(request, 'quiz/take_quiz.html', {'quiz': quiz, 'questions': questions})


# ─────────────────────────────────────────────────────────────
# quiz_result
#
# WHAT: Shows the score, verdict, and full question-by-question
#       breakdown for one specific completed attempt.
# HOW:  get_object_or_404(..., user=request.user, quiz=quiz) makes
#       sure a student can only ever view their own attempts — an
#       attempt ID belonging to a different student simply returns
#       a 404, the same ownership-check pattern used throughout the
#       project (e.g. questions/views.py edit_question).
# ─────────────────────────────────────────────────────────────
@login_required
def quiz_result(request, quiz_id, attempt_id):
    quiz          = get_object_or_404(Quiz, id=quiz_id)
    attempt       = get_object_or_404(QuizAttempt, id=attempt_id, user=request.user, quiz=quiz)
    answers       = attempt.answers.select_related('question', 'selected_choice')
    attempt_count = QuizAttempt.objects.filter(user=request.user, quiz=quiz).count()
    best_attempt  = QuizAttempt.objects.filter(
        user=request.user, quiz=quiz, is_best=True
    ).order_by('-score', '-attempted_at').first()

    return render(request, 'quiz/quiz_result.html', {
        'quiz': quiz, 'attempt': attempt, 'answers': answers,
        'best_attempt': best_attempt, 'attempt_count': attempt_count,
    })

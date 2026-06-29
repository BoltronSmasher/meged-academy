# questions/views.py
#
# WHAT: Seven view functions covering the full Q&A workflow.
# HOW:  question_list   — main page, filters/paginates all questions
#       question_detail — one question + its answers, also handles posting a new answer
#       ask_question    — form to post a new question
#       edit_question / delete_question — owner-only question management
#       edit_answer / delete_answer     — owner-only answer management

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.utils import timezone
from datetime import timedelta, datetime

from .models import Question, Answer
from .forms import QuestionForm, AnswerForm

# ─────────────────────────────────────────────────────────────────────────────
#  question_list
#
#  WHAT: Builds the filtered, paginated list of all questions —
#        status (answered/unanswered), source (admin/student), and
#        date range filters, plus three summary stats.
#  HOW:  select_related('author') and prefetch_related('answers')
#        fetch each question's author and full answer set in just
#        two extra queries total, rather than one extra query per
#        question for the author and another per question for its
#        answers — this matters here because the template checks
#        question.answers.exists() and question.answers.count() for
#        every single question on the page.
# ─────────────────────────────────────────────────────────────────────────────
@login_required
def question_list(request):
    filter_option   = request.GET.get('filter', 'all')
    selected_source = request.GET.get('source', '')
    date_filter     = request.GET.get('date_filter', '')
    date_from       = request.GET.get('date_from', '').strip()
    date_to         = request.GET.get('date_to', '').strip()

    questions = (
        Question.objects
        .select_related('author')
        .prefetch_related('answers')
        .order_by('-created_at')
    )

    # WHY: answers__isnull=False on its own can return duplicate
    # rows for a question with multiple answers (one row per
    # matching answer) — .distinct() collapses that back down to
    # one row per question.
    if filter_option == 'answered':
        questions = questions.filter(answers__isnull=False).distinct()
    elif filter_option == 'unanswered':
        questions = questions.filter(answers__isnull=True)

    if selected_source == 'admin':
        questions = questions.filter(author__is_staff=True)
    elif selected_source == 'student':
        questions = questions.filter(author__is_staff=False)

    # WHY: Wrapped in try/except because a manually edited URL
    # could contain an invalid date string — a bad value is
    # skipped rather than crashing the page.
    now = timezone.now()
    if date_filter == '7_days':
        questions = questions.filter(created_at__gte=now - timedelta(days=7))
    elif date_filter == '30_days':
        questions = questions.filter(created_at__gte=now - timedelta(days=30))
    elif date_filter == 'custom':
        if date_from:
            try:
                questions = questions.filter(
                    created_at__date__gte=datetime.strptime(date_from, '%Y-%m-%d').date()
                )
            except ValueError:
                pass
        if date_to:
            try:
                questions = questions.filter(
                    created_at__date__lte=datetime.strptime(date_to, '%Y-%m-%d').date()
                )
            except ValueError:
                pass

    paginator = Paginator(questions, 10)
    page_obj  = paginator.get_page(request.GET.get('page'))

    # WHAT: Stats calculated separately, across ALL questions —
    #       deliberately ignoring the active filters above, same
    #       pattern used for the stats in other apps (e.g.
    #       myattempts, materials).
    all_qs             = Question.objects.all()
    total_questions    = all_qs.count()
    answered_count     = all_qs.filter(answers__isnull=False).distinct().count()
    my_questions_count = all_qs.filter(author=request.user).count()

    return render(request, 'questions/question_list.html', {
        'page_obj':           page_obj,
        'filter_option':      filter_option,
        'selected_source':    selected_source,
        'date_filter':        date_filter,
        'date_from':          date_from,
        'date_to':            date_to,
        'total_questions':    total_questions,
        'answered_count':     answered_count,
        'my_questions_count': my_questions_count,
    })


# ─────────────────────────────────────────────────────────────────────────────
#  question_detail
#  ANSWERS: ordered newest-first (-created_at) → page 1 shows the latest answers
# ─────────────────────────────────────────────────────────────────────────────
#
# WHAT: Shows one question plus its answers, and handles the "Post
#       Answer" form submission on the same page.
# HOW:  A GET request just displays the page; a POST request (the
#       answer form submitting) creates a new Answer, then notifies
#       the question's author (if it isn't the answerer themselves),
#       then redirects back to this same page.
# WHY:  After posting, the redirect deliberately has no ?apage=
#       parameter, which means it lands back on page 1 of the
#       answers — exactly where the brand new answer appears, since
#       answers are sorted newest-first.
@login_required
def question_detail(request, question_id):
    question = get_object_or_404(Question, id=question_id)

    if request.method == 'POST':
        content = request.POST.get('content', '').strip()
        if content:
            Answer.objects.create(question=question, user=request.user, content=content)
            messages.success(request, 'Answer posted!')
            # WHAT: Sends a notification to the question's author
            #       that their question has a new answer.
            # WHY:  Wrapped in try/except Exception so that if the
            #       notifications app is missing, broken, or this
            #       specific notify_user call fails for any reason,
            #       the answer is still saved successfully and the
            #       student still sees a working page — a failed
            #       notification should never block the core action
            #       of posting an answer.
            # NOTE: question.author != request.user skips notifying
            #       someone about an answer they posted on their own
            #       question themselves.
            try:
                from notifications.utils import notify_user
                if question.author != request.user:
                    notify_user(
                        user=question.author,
                        notif_type='answer',
                        message=f'✅ Your question "{question.title[:50]}" got an answer!',
                        link=f'/questions/{question.id}/',
                    )
            except Exception:
                pass
            # Redirect to page 1 (no ?apage= param) so the new answer is visible
            return redirect('question_detail', question_id=question.id)

    # newest first → page 1 always contains the most recent answers
    all_answers  = question.answers.select_related('user').order_by('-created_at')
    paginator    = Paginator(all_answers, 8)
    answers_page = paginator.get_page(request.GET.get('apage'))

    return render(request, 'questions/question_detail.html', {
        'question':     question,
        'answers_page': answers_page,
    })


# ─────────────────────────────────────────────────────────────────────────────
#  ask_question
#  FIX: this view was missing, causing the AttributeError on startup:
#    "module 'questions.views' has no attribute 'ask_question'"
# ─────────────────────────────────────────────────────────────────────────────
#
# WHAT: Displays and processes the "Ask a New Question" form.
# HOW:  commit=False on form.save() creates the Question object in
#       memory without writing it to the database yet, so author
#       can be set first — request.user is never something the
#       student can type into the form themselves, it's always
#       assigned here on the server side.
@login_required
def ask_question(request):
    if request.method == 'POST':
        form = QuestionForm(request.POST)
        if form.is_valid():
            question        = form.save(commit=False)
            question.author = request.user
            question.save()
            messages.success(request, 'Question Uploaded!')
            return redirect('question_list')
    else:
        form = QuestionForm()
    return render(request, 'questions/ask_question.html', {'form': form})


# ─────────────────────────────────────────────────────────────────────────────
#  edit_question / delete_question
#
#  WHAT: Owner-only editing and deletion of a question.
#  WHY:  get_object_or_404(Question, pk=pk, author=request.user)
#        does two things in one step — finds the question AND
#        confirms it belongs to the logged-in student. If another
#        student's question ID is used, this returns a 404 "Not
#        Found" rather than the question content or any indication
#        it exists, since the author filter simply won't match.
# ─────────────────────────────────────────────────────────────────────────────
@login_required
def edit_question(request, pk):
    question = get_object_or_404(Question, pk=pk, author=request.user)
    if request.method == 'POST':
        form = QuestionForm(request.POST, instance=question)
        if form.is_valid():
            form.save()
            messages.success(request, 'Question Updated!')
            return redirect('question_list')
    else:
        form = QuestionForm(instance=question)
    return render(request, 'questions/edit_question.html', {'form': form, 'question': question})

@login_required
def delete_question(request, pk):
    question = get_object_or_404(Question, pk=pk, author=request.user)
    if request.method == 'POST':
        question.delete()
        messages.success(request, 'Question Deleted!')
        return redirect('question_list')
    return render(request, 'questions/confirm_delete.html', {'question': question})


# ─────────────────────────────────────────────────────────────────────────────
#  edit_answer / delete_answer
#
#  WHAT: Owner-only editing and deletion of an answer.
#  WHY:  Same ownership pattern as edit_question/delete_question
#        above, but checked against user (the answerer) instead of
#        author. Both redirect back to the parent question's detail
#        page rather than the question list, since that's the
#        natural place to land after managing an answer.
# ─────────────────────────────────────────────────────────────────────────────
@login_required
def edit_answer(request, pk):
    answer = get_object_or_404(Answer, pk=pk, user=request.user)
    question = answer.question  # get the related question
    
    if request.method == 'POST':
        form = AnswerForm(request.POST, instance=answer)
        if form.is_valid():
            form.save()
            messages.success(request, 'Answer Updated!')
            return redirect('question_detail', question_id=question.id)
    else:
        form = AnswerForm(instance=answer)
    
    return render(request, 'questions/edit_answer.html', {'form': form, 'answer': answer})

@login_required
def delete_answer(request, pk):
    answer   = get_object_or_404(Answer, pk=pk, user=request.user)
    question = answer.question
    if request.method == 'POST':
        answer.delete()
        messages.success(request, 'Answer Deleted!')
        return redirect('question_detail', question_id=question.id)
    return render(request, 'questions/confirm_delete_answer.html', {'answer': answer})

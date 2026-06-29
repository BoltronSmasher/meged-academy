# adminquestions/views.py
#
# WHAT: Eight view functions covering the full admin question-and-answer
#       workflow — listing questions, reading a thread, posting/editing/
#       deleting answers, and creating/editing/deleting questions.
# HOW:  Every view is guarded by @user_passes_test(is_admin) so only
#       staff users can reach any page in this app.
# WHY:  Keeping all question management behind a single, consistent
#       guard means there is no risk of accidentally leaving one route
#       open to ordinary students.

from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import user_passes_test
from django.utils import timezone
from datetime import timedelta, datetime
from questions.models import Question, Answer
from questions.forms import QuestionForm, AnswerForm
from notifications.utils import notify_user, notify_all_students


# ─────────────────────────────────────────────────────────────
# is_admin
#
# WHAT: Gate function used by every @user_passes_test decorator
#       in this file.
# HOW:  Returns True only when the user is both authenticated and
#       marked as staff (is_staff).
# WHY:  Checking is_authenticated first stops an AnonymousUser
#       object from reaching the is_staff attribute, which would
#       raise an AttributeError instead of a clean redirect.
# ─────────────────────────────────────────────────────────────
def is_admin(user):
    return user.is_authenticated and user.is_staff


# ─────────────────────────────────────────────────────────────
# question_list
#
# WHAT: Builds the filtered, paginated list of all student questions
#       shown on the main admin questions page.
# HOW:  Reads search text, an answered/unanswered toggle, and a date
#       range from the URL, narrows the queryset step by step, then
#       paginates to 15 rows per page.
# WHY:  URL-based filters (GET parameters) keep the current view
#       bookmarkable and shareable — a POST form would lose the
#       filter state on browser back or page refresh.
# NOTE: @user_passes_test redirects any non-staff user to the login
#       page before this function runs.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def question_list(request):
    search      = request.GET.get('q', '').strip()
    filter_opt  = request.GET.get('filter', 'all')
    date_filter = request.GET.get('date_filter', '')
    start_date  = request.GET.get('start_date', '')
    end_date    = request.GET.get('end_date', '')

    questions = Question.objects.all().order_by('-created_at')

    # ===== SEARCH =====
    # WHAT: Narrows results to questions whose title or body contains
    #       the search term.
    # HOW:  Q objects let both fields be checked with a single OR
    #       query instead of two separate filter calls.
    if search:
        questions = questions.filter(
            Q(title__icontains=search) |
            Q(content__icontains=search)
        )

    # ===== ANSWERED / UNANSWERED FILTER =====
    # WHAT: Limits the list to questions that have at least one answer,
    #       or to questions with no answers yet.
    # HOW:  answers__isnull checks for the presence of related Answer
    #       rows via the reverse FK. .distinct() on the "answered" branch
    #       prevents a question with multiple answers from appearing more
    #       than once in the results.
    if filter_opt == 'answered':
        questions = questions.filter(answers__isnull=False).distinct()
    elif filter_opt == 'unanswered':
        questions = questions.filter(answers__isnull=True)

    # ===== DATE FILTER =====
    # WHAT: Restricts results to questions posted within a chosen
    #       time window — last 7 days, last 30 days, or a custom range.
    # WHY:  Custom dates come from URL parameters that can be typed
    #       or pasted by hand, so strptime is wrapped in try/except.
    #       An invalid value (e.g. "abc" or the wrong format) is silently
    #       skipped so the page still loads rather than crashing.
    now = timezone.now()
    if date_filter == '7_days':
        questions = questions.filter(created_at__gte=now - timedelta(days=7))
    elif date_filter == '30_days':
        questions = questions.filter(created_at__gte=now - timedelta(days=30))
    elif date_filter == 'custom':
        if start_date:
            try:
                questions = questions.filter(
                    created_at__date__gte=datetime.strptime(start_date, '%Y-%m-%d').date()
                )
            except ValueError:
                pass
        if end_date:
            try:
                questions = questions.filter(
                    created_at__date__lte=datetime.strptime(end_date, '%Y-%m-%d').date()
                )
            except ValueError:
                pass

    # ===== PAGINATION =====
    # WHAT: Splits the filtered queryset into pages of 15 questions.
    # WHY:  15 rows per page fits the admin table layout without
    #       excessive scrolling, and keeps each page load fast.
    paginator   = Paginator(questions, 15)
    page_number = request.GET.get('page')
    questions   = paginator.get_page(page_number)

    return render(request, 'adminquestions/question_list.html', {
        'questions':     questions,
        'search_query':  search,
        'filter_option': filter_opt,
        'date_filter':   date_filter,
        'start_date':    start_date,
        'end_date':      end_date,
    })


# ─────────────────────────────────────────────────────────────
# question_detail
#
# WHAT: Loads a single question and all its answers, with the
#       answer list paginated and a blank reply form pre-rendered
#       at the bottom of the page.
# HOW:  get_object_or_404 fetches the question or returns a clean
#       "Not Found" response if the pk doesn't exist.
#       select_related('user') fetches each answer's author in
#       the same database query instead of one query per answer.
# WHY:  Without select_related, a page with 20 replies would fire
#       20 extra queries just to load each replier's username —
#       one joined query is far more efficient.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def question_detail(request, pk):
    question = get_object_or_404(Question, pk=pk)
    answers  = question.answers.select_related('user').order_by('-created_at')
    form     = AnswerForm()

    # ===== PAGINATION =====
    # WHAT: Splits the answer list into pages of 8 to keep the page
    #       readable even on questions that have many replies.
    paginator   = Paginator(answers, 8)
    page_number = request.GET.get('page')
    answers     = paginator.get_page(page_number)

    return render(request, 'adminquestions/question_detail.html', {
        'question': question,
        'answers':  answers,
        'form':     form,
    })


# ─────────────────────────────────────────────────────────────
# post_answer
#
# WHAT: Saves a new answer to a question and notifies the student
#       who originally asked it.
# HOW:  commit=False lets the answer object be created in memory
#       first so the question and user can be attached before the
#       row is written to the database.
#       notify_user then sends an in-app notification to the
#       question's author linking back to their thread.
# WHY:  Notifying the student immediately means they know their
#       question has been addressed without having to check back
#       manually.
# NOTE: Only handles POST — a GET request to this URL simply
#       redirects back to the detail page without doing anything.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def post_answer(request, pk):
    question = get_object_or_404(Question, pk=pk)
    if request.method == 'POST':
        form = AnswerForm(request.POST)
        if form.is_valid():
            answer          = form.save(commit=False)
            answer.question = question
            answer.user     = request.user
            answer.save()
            notify_user(
                user=question.author,        # the student who asked
                notif_type='answer',
                message=f'✅ Your question "{question.title[:50]}…" was answered!',
                link=f'/questions/{question.pk}/',
            )
    return redirect('adminquestions:question_detail', pk=pk)


# ─────────────────────────────────────────────────────────────
# ask_question
#
# WHAT: Lets an admin create a new question on behalf of the school
#       (e.g. to seed a discussion thread or post a FAQ).
# HOW:  On GET, renders a blank QuestionForm. On POST, validates
#       the submission, sets the author to the current admin, saves,
#       and redirects to the question list.
# WHY:  Admins may need to post reference questions that students
#       can then read and reply to, so the same Question model is
#       reused rather than a separate admin-only post type.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def ask_question(request):
    if request.method == 'POST':
        form = QuestionForm(request.POST)
        if form.is_valid():
            question        = form.save(commit=False)
            question.author = request.user
            question.save()
            return redirect('adminquestions:question_list')
    else:
        form = QuestionForm()
    return render(request, 'adminquestions/ask_question.html', {'form': form})


# ─────────────────────────────────────────────────────────────
# edit_question
#
# WHAT: Lets the original author of a question update its title
#       or content.
# HOW:  After fetching the question, the view checks that the
#       logged-in user is the one who posted it. If not, it
#       redirects silently back to the detail page.
#       On a valid POST, the form is saved with instance=question
#       so only the existing row is updated — no duplicate is created.
# WHY:  Restricting edits to the original author prevents one admin
#       from accidentally overwriting a question posted by another.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def edit_question(request, pk):
    question = get_object_or_404(Question, pk=pk)

    # WHAT: Author-only guard — redirect anyone else before showing
    #       the edit form.
    if request.user != question.author:
        return redirect('adminquestions:question_detail', pk=question.pk)

    if request.method == 'POST':
        form = QuestionForm(request.POST, instance=question)
        if form.is_valid():
            form.save()
            return redirect('adminquestions:question_detail', pk=question.pk)
    else:
        form = QuestionForm(instance=question)
    return render(request, 'adminquestions/edit_question.html', {
        'form':     form,
        'question': question,
    })


# ─────────────────────────────────────────────────────────────
# edit_answer
#
# WHAT: Lets an admin update the content of an existing answer.
# HOW:  Works the same way as edit_question — the form is
#       initialised with the existing Answer instance on GET and
#       saved in-place on a valid POST.
# NOTE: No author check here — any admin can correct any answer,
#       which is appropriate because answer quality matters more
#       than authorship in a support context.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def edit_answer(request, pk):
    answer = get_object_or_404(Answer, pk=pk)
    if request.method == 'POST':
        form = AnswerForm(request.POST, instance=answer)
        if form.is_valid():
            form.save()
            return redirect('adminquestions:question_detail', pk=answer.question.pk)
    else:
        form = AnswerForm(instance=answer)
    return render(request, 'adminquestions/edit_answer.html', {
        'form':   form,
        'answer': answer,
    })


# ─────────────────────────────────────────────────────────────
# delete_question
#
# WHAT: Permanently removes a question and all its answers.
# HOW:  A GET request shows a confirmation page. A POST request
#       performs the actual deletion and redirects to the list.
# WHY:  The two-step GET→POST pattern prevents accidental deletion
#       from a misclick — the admin must explicitly confirm before
#       anything is removed.
# NOTE: Deleting a Question also cascades to its answers because
#       the Answer model's FK uses on_delete=CASCADE.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def delete_question(request, pk):
    question = get_object_or_404(Question, pk=pk)
    if request.method == 'POST':
        question.delete()
        return redirect('adminquestions:question_list')
    return render(request, 'adminquestions/confirm_delete.html', {'question': question})


# ─────────────────────────────────────────────────────────────
# delete_answer
#
# WHAT: Permanently removes a single answer from a question thread.
# HOW:  question_pk is captured before the answer is deleted so the
#       redirect back to the detail page still has a valid pk to use.
# WHY:  Without capturing question_pk first, answer.question.pk
#       would no longer be accessible after answer.delete() clears
#       the object from memory.
# NOTE: Same GET-confirms / POST-deletes pattern as delete_question.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def delete_answer(request, pk):
    answer      = get_object_or_404(Answer, pk=pk)

    # WHAT: Save the parent question's pk before deleting the answer
    #       so the redirect target is still available afterwards.
    question_pk = answer.question.pk

    if request.method == 'POST':
        answer.delete()
        return redirect('adminquestions:question_detail', pk=question_pk)
    return render(request, 'adminquestions/confirm_delete_answer.html', {'answer': answer})

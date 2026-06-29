# adminquiz/views.py
#
# WHAT: View functions for every admin quiz management page — listing,
#       creating, editing, deleting quizzes, and the same CRUD operations
#       for individual questions and their answer choices.
# HOW:  Every view is protected by @user_passes_test(is_admin), which
#       checks the custom is_admin guard before the function body runs.
#       Quiz and question lookups use get_object_or_404 throughout, so any
#       request for a non-existent ID returns a clean 404 instead of crashing.
# NOTE: After any change to forms.py or models.py that affects the fields
#       handled here, review the corresponding template and formset factory
#       to make sure field names stay in sync.

from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta, datetime
from quiz.models import Quiz, Question, Choice
from .forms import QuizForm, QuestionForm, AddChoiceFormSet, EditChoiceFormSet
from notifications.utils import notify_user, notify_all_students

User = get_user_model()


# ─────────────────────────────────────────────────────────────
# is_admin  (access guard)
#
# WHAT: A simple predicate used by every @user_passes_test decorator
#       in this file — returns True only for authenticated staff users.
# WHY:  Centralising the check in one function means changing "what makes
#       an admin" (e.g. switching from is_staff to a custom permission)
#       only requires editing this single place rather than every view.
# NOTE: user.is_authenticated is checked first to guard against the
#       anonymous user object, which does not have is_staff.
# ─────────────────────────────────────────────────────────────
def is_admin(user):
    return user.is_authenticated and user.is_staff


# ─────────────────────────────────────────────────────────────
# quiz_list_admin
#
# WHAT: The main admin quiz management page — a filtered, sorted,
#       subject-grouped list of all quizzes on the platform.
# HOW:  Reads every filter value from the URL, narrows the queryset
#       step by step, then groups the result by subject into a
#       grouped_data dict that the template iterates over.
# WHY:  Grouping by subject in the view (rather than in the template)
#       keeps the template logic simple and makes the grouping easy
#       to unit-test. URL-based filters mean any filtered view can be
#       bookmarked or shared as a link without losing state.
# NOTE: The instructor dropdown is populated from users who have
#       actually created at least one quiz (created_quizzes__isnull=False),
#       so the list stays relevant and doesn't grow with every staff account.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def quiz_list_admin(request):
    # ── Read all filter / sort values from the URL ──
    subject           = request.GET.get('subject', 'all')
    search            = request.GET.get('search', '').strip()
    sort              = request.GET.get('sort', 'newest')
    date_filter       = request.GET.get('date_filter', '')
    start_date        = request.GET.get('start_date', '')
    end_date          = request.GET.get('end_date', '')
    category          = request.GET.get('category', '').strip()
    instructor_filter = request.GET.get('instructor', '').strip()

    quizzes = Quiz.objects.all()

    # ── Apply filters step by step ──
    if subject and subject != 'all':
        quizzes = quizzes.filter(subject=subject)

    if search:
        quizzes = quizzes.filter(
            Q(title__icontains=search) | Q(description__icontains=search)
        )

    if category:
        quizzes = quizzes.filter(category=category)

    # WHAT: Filters by the instructor's database ID rather than username.
    # WHY:  IDs are stable; usernames can change. Using the ID also avoids
    #       case-sensitivity issues that would arise with a text match.
    if instructor_filter:
        quizzes = quizzes.filter(created_by__id=instructor_filter)

    # ── Date filters ──
    # WHAT: Narrows results to quizzes created within the chosen window.
    # HOW:  'custom' parses free-text date inputs inside try/except blocks.
    # WHY:  URL parameters can be edited by hand, so an invalid date string
    #       (e.g. "banana") must be silently skipped rather than allowed to
    #       crash the page with an unhandled ValueError.
    now = timezone.now()
    if date_filter == '7_days':
        quizzes = quizzes.filter(created_at__gte=now - timedelta(days=7))
    elif date_filter == '30_days':
        quizzes = quizzes.filter(created_at__gte=now - timedelta(days=30))
    elif date_filter == 'custom':
        if start_date:
            try:
                quizzes = quizzes.filter(
                    created_at__date__gte=datetime.strptime(start_date, '%Y-%m-%d').date()
                )
            except ValueError:
                pass
        if end_date:
            try:
                quizzes = quizzes.filter(
                    created_at__date__lte=datetime.strptime(end_date, '%Y-%m-%d').date()
                )
            except ValueError:
                pass

    # ── Sorting ──
    # WHAT: Orders the queryset by the admin's chosen sort preference.
    # HOW:  Lower() performs a case-insensitive alphabetical sort so that
    #       "algebra" and "Algebra" sort together rather than uppercase
    #       titles always appearing before lowercase ones.
    from django.db.models.functions import Lower
    if sort == 'oldest':
        quizzes = quizzes.order_by('created_at')
    elif sort == 'title_az':
        quizzes = quizzes.order_by(Lower('title'))
    elif sort == 'title_za':
        quizzes = quizzes.order_by(Lower('title').desc())
    else:  # 'newest' is the default
        quizzes = quizzes.order_by('-created_at')

    # ── Group by subject ──
    # WHAT: Builds a dict keyed by subject code, each value holding the
    #       display name, quiz list, and count for that subject.
    # HOW:  Only subjects that actually appear in the current filtered
    #       queryset are included, so the template never renders an
    #       empty subject section.
    # WHY:  Grouping here (rather than in the template with nested loops
    #       and {% regroup %}) is easier to read and easier to test.
    subject_dict     = dict(Quiz.SUBJECT_CHOICES)
    available_codes  = quizzes.values_list('subject', flat=True).distinct()

    if subject and subject != 'all':
        subjects_to_show = [subject] if subject in subject_dict else []
    else:
        subjects_to_show = [
            code for code, _ in Quiz.SUBJECT_CHOICES if code in available_codes
        ]

    grouped_data = {}
    for code in subjects_to_show:
        qs = quizzes.filter(subject=code)
        grouped_data[code] = {
            'display': subject_dict[code],
            'quizzes': list(qs),
            'count':   qs.count(),
        }

    total_count = quizzes.count()

    # ── Instructor dropdown data ──
    # WHAT: Only users who have created at least one quiz appear in the
    #       instructor filter dropdown.
    # WHY:  Showing every staff account would clutter the dropdown with
    #       names that would never match any quiz.
    all_instructors = User.objects.filter(
        created_quizzes__isnull=False
    ).distinct().order_by('username')

    return render(request, 'adminquiz/quiz_list_admin.html', {
        'grouped_data':         grouped_data,
        'subjects':             Quiz.SUBJECT_CHOICES,
        'selected_subject':     subject,
        'search_query':         search,
        'sort_order':           sort,
        'date_filter':          date_filter,
        'start_date':           start_date,
        'end_date':             end_date,
        'category_choices':     Quiz.CATEGORY_CHOICES,
        'selected_category':    category,
        'all_instructors':      all_instructors,
        'instructor_filter':    instructor_filter,
        'total_count':          total_count,
    })


# ─────────────────────────────────────────────────────────────
# create_quiz
#
# WHAT: Handles the "Create Quiz" form — both the blank GET render
#       and the POST submission that saves a new quiz.
# HOW:  On valid POST, the quiz is saved with commit=False first so
#       that created_by can be set to the current admin before the
#       record is written to the database.
#       A platform-wide notification is then sent to all students so
#       they know a new quiz is available.
# WHY:  Setting created_by here (rather than in the form) keeps the
#       form reusable and prevents an admin from accidentally assigning
#       a quiz to someone else by manipulating a hidden field.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def create_quiz(request):
    if request.method == 'POST':
        form = QuizForm(request.POST)
        if form.is_valid():
            quiz            = form.save(commit=False)
            quiz.created_by = request.user
            quiz.save()
            # WHAT: Notifies every student (except the creating admin)
            #       that a new quiz is available.
            # WHY:  Students don't monitor the admin panel, so an in-app
            #       notification is the most reliable way to surface new content.
            notify_all_students(
                notif_type='quiz',
                message=f'🧠 New quiz available: "{quiz.title}"',
                link=f'/quizzes/{quiz.pk}/',
                exclude_user=request.user,
            )
            messages.success(request, f'Quiz "{quiz.title}" created.')
            return redirect('adminquiz:quiz_list_admin')
    else:
        form = QuizForm()
    return render(request, 'adminquiz/create_quiz.html', {'form': form})


# ─────────────────────────────────────────────────────────────
# quiz_detail_admin
#
# WHAT: Read-only detail page for a single quiz, showing its metadata
#       and the full list of questions with their answer choices.
# HOW:  get_object_or_404 looks up the quiz by its id; if no match
#       is found it returns a 404 instead of raising an unhandled error.
# WHY:  The detail page is also the hub that links out to edit, delete,
#       and add-question actions, so it deliberately does no data
#       modification itself.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def quiz_detail_admin(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id)
    return render(request, 'adminquiz/quiz_detail_admin.html', {'quiz': quiz})


# ─────────────────────────────────────────────────────────────
# edit_quiz
#
# WHAT: Lets an admin update the metadata of an existing quiz
#       (title, description, subject, category, etc.).
# HOW:  On GET, the form is pre-populated with the quiz's current
#       values via instance=quiz. On valid POST, form.save() writes
#       only the fields declared in QuizForm.
# WHY:  Passing instance=quiz to the form on POST (not just on GET)
#       is what tells Django to UPDATE the existing row rather than
#       INSERT a new one. created_by is intentionally not included in
#       QuizForm.fields, so it can never be overwritten here regardless
#       of what is submitted.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def edit_quiz(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id)
    if request.method == 'POST':
        form = QuizForm(request.POST, instance=quiz)
        if form.is_valid():
            form.save()   # intentionally does NOT overwrite created_by
            messages.success(request, f'Quiz "{quiz.title}" updated.')
            return redirect('adminquiz:quiz_detail_admin', quiz_id=quiz.id)
    else:
        form = QuizForm(instance=quiz)
    return render(request, 'adminquiz/edit_quiz.html', {'form': form, 'quiz': quiz})


# ─────────────────────────────────────────────────────────────
# delete_quiz
#
# WHAT: Two-step delete for a quiz — GET shows a confirmation page,
#       POST performs the actual deletion.
# HOW:  The quiz (and all its questions via CASCADE) is only deleted
#       on a POST request, never on GET.
# WHY:  Requiring a POST before deleting prevents accidental deletion
#       if a URL is prefetched by a browser, crawled by a bot, or
#       simply visited by mistake.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def delete_quiz(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id)
    if request.method == 'POST':
        quiz.delete()
        messages.success(request, 'Quiz deleted.')
        return redirect('adminquiz:quiz_list_admin')
    return render(request, 'adminquiz/delete_quiz.html', {'quiz': quiz})


# ─────────────────────────────────────────────────────────────
# add_question
#
# WHAT: Adds a new question (and its answer choices) to an existing quiz.
# HOW:  Uses two forms in tandem — QuestionForm for the question text and
#       AddChoiceFormSet for its answer choices. Both must be valid before
#       anything is saved.
#       The question is saved with commit=False first so that question.quiz
#       can be set before the row is inserted. The formset's instance is then
#       pointed at the saved question before formset.save() runs, so every
#       choice FK links to the correct question.
# WHY:  Saving the question before the formset is mandatory: the choice rows
#       need a valid question_id FK value to insert against, and that ID only
#       exists once the question is in the database.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def add_question(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id)
    if request.method == 'POST':
        q_form  = QuestionForm(request.POST)
        formset = AddChoiceFormSet(request.POST)
        if q_form.is_valid() and formset.is_valid():
            question         = q_form.save(commit=False)
            question.quiz    = quiz
            question.save()
            formset.instance = question
            formset.save()
            messages.success(request, 'Question and choices added.')
            return redirect('adminquiz:quiz_detail_admin', quiz_id=quiz.id)
    else:
        q_form  = QuestionForm()
        formset = AddChoiceFormSet()
    return render(request, 'adminquiz/add_question.html', {
        'quiz': quiz, 'q_form': q_form, 'formset': formset
    })


# ─────────────────────────────────────────────────────────────
# edit_question_admin
#
# WHAT: Updates the text and answer choices of an existing question.
# HOW:  Uses EditChoiceFormSet (which has can_delete=True) so the admin
#       can remove existing choices as well as editing or adding new ones.
#       Both QuestionForm and EditChoiceFormSet must be valid before either
#       is saved, so partial updates never reach the database.
# WHY:  Using EditChoiceFormSet (rather than AddChoiceFormSet) here matters
#       because EditChoiceFormSet knows about existing Choice rows — it will
#       update them in place rather than inserting duplicates.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def edit_question_admin(request, pk):
    question = get_object_or_404(Question, pk=pk)
    if request.method == 'POST':
        q_form  = QuestionForm(request.POST, instance=question)
        formset = EditChoiceFormSet(request.POST, instance=question)
        if q_form.is_valid() and formset.is_valid():
            q_form.save()
            formset.save()
            messages.success(request, 'Question updated.')
            return redirect('adminquiz:quiz_detail_admin', quiz_id=question.quiz.id)
    else:
        q_form  = QuestionForm(instance=question)
        formset = EditChoiceFormSet(instance=question)
    return render(request, 'adminquiz/edit_question_admin.html', {
        'q_form': q_form, 'formset': formset, 'question': question
    })


# ─────────────────────────────────────────────────────────────
# delete_question_admin
#
# WHAT: Two-step delete for a single question — GET shows a
#       confirmation page, POST performs the deletion and redirects
#       back to the parent quiz detail page.
# HOW:  quiz_id is captured from question.quiz.id before the question
#       is deleted, because once question.delete() runs the object no
#       longer has a valid FK to follow.
# WHY:  Storing quiz_id in a local variable before deletion prevents
#       an AttributeError that would occur if the code tried to read
#       question.quiz.id after the row had already been removed from
#       the database.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def delete_question_admin(request, pk):
    question = get_object_or_404(Question, pk=pk)
    quiz_id  = question.quiz.id   # saved before deletion so redirect still works
    if request.method == 'POST':
        question.delete()
        messages.success(request, 'Question deleted.')
        return redirect('adminquiz:quiz_detail_admin', quiz_id=quiz_id)
    return render(request, 'adminquiz/confirm_delete_question.html', {'question': question})

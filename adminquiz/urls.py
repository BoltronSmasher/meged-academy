# adminquiz/urls.py
#
# WHAT: Maps every URL in the admin quiz section to its view function
#       in views.py.
# HOW:  Quiz-level URLs all begin with an optional <int:quiz_id> segment.
#       Question-level URLs live under the 'question/' prefix and use <int:pk>
#       instead, keeping the two resource types clearly separated.
# WHY:  Separating quiz and question URL patterns (quiz_id vs pk) makes it
#       immediately clear at a glance which resource a URL targets, and avoids
#       any ambiguity when both IDs appear in the same request cycle.
# NOTE: app_name = 'adminquiz' creates a namespace so these URLs can be
#       referenced as 'adminquiz:create_quiz' etc. without clashing with
#       identically named URLs in other apps (e.g. a student-facing quiz app
#       might also have a URL called 'quiz_detail').

from django.urls import path
from . import views

app_name = 'adminquiz'

urlpatterns = [
    # ── Quiz-level URLs ──────────────────────────────────────────────────────
    # WHAT: The five standard CRUD operations for a quiz (list, create, detail,
    #       edit, delete), plus a route to add a question to a specific quiz.
    # HOW:  '' maps to the filtered list; all other quiz routes include the
    #       quiz's database ID captured as quiz_id from the URL.
    path('',                          views.quiz_list_admin,    name='quiz_list_admin'),
    path('create/',                   views.create_quiz,        name='create_quiz'),
    path('<int:quiz_id>/',            views.quiz_detail_admin,  name='quiz_detail_admin'),
    path('<int:quiz_id>/edit/',       views.edit_quiz,          name='edit_quiz'),
    path('<int:quiz_id>/delete/',     views.delete_quiz,        name='delete_quiz'),
    path('<int:quiz_id>/add-question/', views.add_question,     name='add_question'),

    # ── Question-level URLs ──────────────────────────────────────────────────
    # WHAT: Edit and delete routes for a single question.
    # HOW:  Questions are looked up directly by their own pk rather than by
    #       quiz_id, because the view can retrieve the parent quiz through the
    #       question's FK relationship (question.quiz).
    # WHY:  Routing via the question's own pk keeps the URL short and avoids
    #       repeating the quiz_id in the path when the view doesn't need it to
    #       locate the question.
    path('question/<int:pk>/edit/',   views.edit_question_admin,   name='edit_question_admin'),
    path('question/<int:pk>/delete/', views.delete_question_admin, name='delete_question_admin'),
]

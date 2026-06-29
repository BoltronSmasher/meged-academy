# adminquestions/urls.py
#
# WHAT: Maps every URL in this app to its view function.
# HOW:  app_name = 'adminquestions' creates a namespace so these
#       URL names (e.g. 'question_list') can be referenced as
#       'adminquestions:question_list' without clashing with
#       identically named URLs in other apps.
# NOTE: Answer-specific routes use the 'answer/' prefix to keep
#       them visually distinct from question routes at a glance —
#       both operate on integer PKs so the prefix is the only
#       thing that tells them apart in the URL.

from django.urls import path
from . import views

app_name = 'adminquestions'

urlpatterns = [
    # ── Question routes ──────────────────────────────────────
    # List of all questions (main page)
    path('', views.question_list, name='question_list'),

    # Form for an admin to post a new question
    path('ask/', views.ask_question, name='ask_question'),

    # Full thread view for one question, identified by its pk
    path('<int:pk>/', views.question_detail, name='question_detail'),

    # POST-only: submit a new answer to the question at <pk>
    path('<int:pk>/answer/', views.post_answer, name='post_answer'),

    # Edit or delete a question by its pk
    path('<int:pk>/edit/', views.edit_question, name='edit_question'),
    path('<int:pk>/delete/', views.delete_question, name='delete_question'),

    # ── Answer routes ─────────────────────────────────────────
    # NOTE: 'answer/<pk>/' keeps answer URLs separate from question
    #       URLs even though both use integer PKs.
    path('answer/<int:pk>/edit/', views.edit_answer, name='edit_answer'),
    path('answer/<int:pk>/delete/', views.delete_answer, name='delete_answer'),
]

# questions/urls.py
#
# WHAT: Maps seven URLs to the seven view functions in views.py.
# NOTE: No app_name namespace here — every {% url %} reference in
#       this app's templates uses the bare name (e.g.
#       {% url 'question_list' %}, {% url 'edit_question' %}),
#       same pattern as attendance/dashboard/materials.

from django.urls import path
from . import views

urlpatterns = [
    path('', views.question_list, name='question_list'),
    path('questions/<int:question_id>/', views.question_detail, name='question_detail'),
    path('ask/', views.ask_question, name='ask_question'),
    path('edit/<int:pk>/', views.edit_question, name='edit_question'),
    path('delete/<int:pk>/', views.delete_question, name='delete_question'),
    path('answer/edit/<int:pk>/', views.edit_answer, name='edit_answer'),
    path('answer/delete/<int:pk>/', views.delete_answer, name='delete_answer'),

]

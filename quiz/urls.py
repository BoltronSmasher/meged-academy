# quiz/urls.py
#
# WHAT: Maps four URLs to the four view functions in views.py.
# WHY:  app_name is REQUIRED here because templates throughout the
#       project reference these URLs with a namespace prefix, e.g.
#       {% url 'quiz:quiz_list' %} and {% url 'quiz:quiz_result' ... %}
#       (used in myattempts/my_attempts.html as well as this app's
#       own templates). Without app_name set, those lookups would
#       fail with a NoReverseMatch error.

from django.urls import path
from . import views

app_name = "quiz"

urlpatterns = [
    path('', views.quiz_list, name='quiz_list'),
    path('<int:quiz_id>/', views.quiz_detail, name='quiz_detail'),
    path('take/<int:quiz_id>/', views.take_quiz, name='take_quiz'),
    path('result/<int:quiz_id>/<int:attempt_id>/', views.quiz_result, name='quiz_result'),
]

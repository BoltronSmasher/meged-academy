# questions/forms.py
#
# WHAT: Two simple ModelForms — one for asking/editing a question,
#       one for posting/editing an answer.
# HOW:  Both forms only expose the fields a student should be able
#       to type — author/user, question, and created_at are all set
#       in views.py instead, never directly by the person filling
#       out the form.

from django import forms
from .models import Question, Answer


class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = ['title', 'content']
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'Enter a short title...'}),
            'content': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Describe your question...'}),
        }


class AnswerForm(forms.ModelForm):
    class Meta:
        model = Answer
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={
                'rows': 2,
                'placeholder': 'Write your answer...',
            })
        }

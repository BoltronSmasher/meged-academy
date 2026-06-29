# adminquiz/forms.py
#
# WHAT: All Django forms and inline formsets used by the admin quiz
#       views — one form for quizzes, one for questions, and two
#       formset factories for answer choices (add vs edit).
# HOW:  QuizForm and QuestionForm are standard ModelForms. The choice
#       formsets are built with inlineformset_factory, which wires the
#       FK relationship between Question and Choice automatically.
# WHY:  Keeping the two formset variants (AddChoiceFormSet and
#       EditChoiceFormSet) separate lets their behaviour differ — the
#       add formset starts with 4 blank rows and disallows deletion,
#       while the edit formset starts with 1 extra blank row and
#       allows deletion of existing choices.
# NOTE: Both formset factories share _BaseChoiceForm so that the field
#       list and widget configuration only need to be defined once.

from django import forms
from django.forms import inlineformset_factory

from quiz.models import Quiz, Question, Choice


# ─────────────────────────────────────────────────────────────
# QuizForm
#
# WHAT: Handles creating and editing a quiz's core fields —
#       title, description, subject, category, video lock settings,
#       attempt limit, and time limit.
# HOW:  __init__ overrides make selected fields optional and add a
#       placeholder "None" option to the FK/choice dropdowns so that
#       the form renders cleanly without forcing a selection.
# WHY:  Fields like description, time_limit, and max_attempts are
#       genuinely optional in the data model, so marking them
#       required=False here prevents the form from rejecting quizzes
#       that don't need those values. Without the empty_label override
#       the dropdowns would show a blank first option with no label,
#       which is confusing for the admin user.
# NOTE: created_by is deliberately excluded from the fields list.
#       It is set programmatically in the create_quiz view instead,
#       so an admin can never accidentally assign a quiz to someone
#       else through this form.
# ─────────────────────────────────────────────────────────────
class QuizForm(forms.ModelForm):
    class Meta:
        model  = Quiz
        fields = [
            'title',
            'description',
            'subject',
            'category',
            'required_video',
            'require_video_to_unlock',
            'max_attempts',
            'time_limit',
        ]
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'qz-form-input',
                'placeholder': 'Quiz title…',
            }),
            'description': forms.Textarea(attrs={
                'class': 'qz-form-textarea',
                'rows': 3,
                'placeholder': 'Brief description (optional)…',
            }),
            'subject':                 forms.Select(attrs={'class': 'qz-form-select'}),
            'category':                forms.Select(attrs={'class': 'qz-form-select'}),
            'required_video':          forms.Select(attrs={'class': 'qz-form-select'}),
            'require_video_to_unlock': forms.CheckboxInput(),
            'max_attempts':            forms.Select(attrs={'class': 'qz-form-select'}),
            'time_limit':              forms.NumberInput(attrs={
                'class': 'qz-form-input',
                'min': 1,
                'placeholder': 'Minutes (blank = no limit)',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # WHAT: Removes the "this field is required" constraint for fields
        #       that are optional in the data model.
        optional = ['description', 'required_video', 'max_attempts', 'time_limit']
        for f in optional:
            if f in self.fields:
                self.fields[f].required = False
        # WHAT: Replaces the blank first <option> with a readable label
        #       so the admin can tell at a glance that nothing is selected.
        for f in ['required_video', 'max_attempts']:
            if f in self.fields:
                self.fields[f].empty_label = '— None —'


# ─────────────────────────────────────────────────────────────
# QuestionForm
#
# WHAT: A minimal form for the text of a single quiz question.
# HOW:  Only exposes the 'text' field; all other Question attributes
#       (e.g. the FK to Quiz) are set programmatically in the view.
# WHY:  Keeping the form small means the admin only sees what they
#       need to fill in — the quiz association is handled automatically
#       and never needs to appear as a dropdown here.
# ─────────────────────────────────────────────────────────────
class QuestionForm(forms.ModelForm):
    class Meta:
        model  = Question
        fields = ['text']
        widgets = {
            'text': forms.Textarea(attrs={
                'class': 'qz-form-textarea',
                'rows': 2,
                'placeholder': 'Enter the question text…',
            }),
        }


# ─────────────────────────────────────────────────────────────
# _BaseChoiceForm  (internal — not used directly in views)
#
# WHAT: Defines the field list and widget configuration shared by
#       both choice formset factories below.
# WHY:  Defining the form once and referencing it in both factories
#       ensures that any future widget or field change only needs to
#       be made in one place.
# NOTE: The leading underscore signals that this class is private to
#       this module and should not be imported elsewhere.
# ─────────────────────────────────────────────────────────────
class _BaseChoiceForm(forms.ModelForm):
    class Meta:
        model   = Choice
        fields  = ['text', 'is_correct']
        widgets = {
            'text': forms.TextInput(attrs={
                'class': 'qz-form-input',
                'placeholder': 'Choice text…',
            }),
            'is_correct': forms.CheckboxInput(),
        }


# ─────────────────────────────────────────────────────────────
# AddChoiceFormSet / EditChoiceFormSet
#
# WHAT: Inline formsets that link Choice rows to a parent Question.
# HOW:  inlineformset_factory builds a formset class automatically
#       using the Question→Choice FK. The 'instance' kwarg in the view
#       tells Django which Question's choices to load or save.
# WHY:  Two separate formsets are needed because their behaviour differs:
#       - AddChoiceFormSet: 4 blank rows, no deletion allowed — suited
#         to creating a brand-new question where the admin fills in all
#         choices at once.
#       - EditChoiceFormSet: 1 extra blank row, deletion allowed —
#         suited to updating an existing question where some choices
#         already exist and may need to be removed.
# NOTE: extra=4 means Django renders 4 blank choice rows for new
#       questions. Admins can add more via the JS addChoiceForm()
#       helper; Django's management form tracks the running total.
# ─────────────────────────────────────────────────────────────
AddChoiceFormSet = inlineformset_factory(
    Question, Choice,
    form=_BaseChoiceForm,
    extra=4,
    can_delete=False,
)

EditChoiceFormSet = inlineformset_factory(
    Question, Choice,
    form=_BaseChoiceForm,
    extra=1,
    can_delete=True,
)

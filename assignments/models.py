# assignments/models.py
#
# WHAT: Defines the database tables for the Assignments feature.
# HOW:  Two tables — Assignment (the task itself, posted by an
#       instructor) and Submission (a student's answer to one
#       assignment, plus its grade and feedback once marked).

from django.db import models
from django.conf import settings
from django.utils import timezone


# ─────────────────────────────────────────────────────────────
# Assignment
#
# WHAT: One row = one assignment posted to students. Stores its
#       title, description, subject, due date, an optional
#       attached file, who posted it, and when it was created.
# HOW:  subject is restricted to a fixed list (SUBJECT_CHOICES)
#       instead of free text, so filtering by subject is reliable.
# WHY:  posted_by uses on_delete=SET_NULL rather than CASCADE —
#       if the instructor's account is deleted, the assignment
#       stays in the database with posted_by simply cleared,
#       instead of the assignment (and all its submissions) being
#       deleted along with the account.
# ─────────────────────────────────────────────────────────────
class Assignment(models.Model):
    SUBJECT_CHOICES = [
        ('Math', 'Mathematics'),
        ('Eng', 'English Language'),
        ('Phy', 'Physics'),
        ('Chem', 'Chemistry'),
        ('Bio', 'Biology'),
        ('Agri', 'Agricultural Science'),
        ('Comp', 'Computer Science'),
        ('TD', 'Technical Drawing'),
        ('Health', 'Health Science'),
        ('Lit', 'Literature in English'),
        ('Govt', 'Government'),
        ('Hist', 'History'),
        ('CRS', 'Christian Religious Studies'),
        ('Civic', 'Civic Education'),
        ('Lang', 'Languages'),
        ('Econs', 'Economics'),
        ('Comm', 'Commerce'),
        ('Acct', 'Financial Accounting'),
        ('Bus', 'Business Studies'),
        ('Office', 'Office Practice'),
        ('Mkt', 'Marketing'),
        ('General', 'General Studies'),
    ]

    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    subject = models.CharField(max_length=50, choices=SUBJECT_CHOICES)
    due_date = models.DateTimeField()
    file = models.FileField(upload_to="assignments/files/", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    posted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)

    def __str__(self):
        return f"{self.title} ({self.get_subject_display()})"

    @property
    def due_date_aware(self):
        # WHAT: Returns due_date guaranteed to be timezone-aware.
        # WHY:  Django stores datetimes in UTC internally, but a
        #       due_date saved without timezone info (a "naive"
        #       datetime) cannot be safely compared to timezone.now(),
        #       which is always aware — comparing the two directly
        #       would raise an error. This property fixes that by
        #       attaching timezone info only if it's missing.
        return self.due_date if timezone.is_aware(self.due_date) else timezone.make_aware(self.due_date)


# ─────────────────────────────────────────────────────────────
# Submission
#
# WHAT: One row = one student's submitted answer to one
#       assignment, along with its grade and feedback once
#       an instructor has marked it.
# HOW:  Both file and text_answer are optional at the database
#       level — the rule that at least one of them is required
#       is enforced in forms.py, not here.
# WHY:  grade is left blank/null until graded, which is how the
#       app tells "submitted but not yet graded" apart from
#       "graded" — checked in the templates as
#       {% if submission.grade is not None %}.
# ─────────────────────────────────────────────────────────────
class Submission(models.Model):
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE)
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    file = models.FileField(upload_to="assignments/submissions/", blank=True, null=True)
    text_answer = models.TextField(blank=True, null=True)
    submitted_at = models.DateTimeField(auto_now_add=True)

    grade = models.PositiveIntegerField(blank=True, null=True, help_text="Grade out of 100")
    feedback = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.student.username} → {self.assignment.title}"

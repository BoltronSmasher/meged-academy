# quiz/models.py
#
# WHAT: Defines the database tables for the Quiz feature.
# HOW:  Four tables — Quiz (the quiz itself and its rules),
#       Question (one question belonging to a quiz), Choice (one
#       answer option belonging to a question), QuizAttempt (one
#       student's full attempt at a quiz), and AttemptAnswer (one
#       student's chosen answer to one question within an attempt).

from django.db import models
from django.conf import settings
from videos.models import Video


# ─────────────────────────────────────────────────────────────
# Quiz
#
# WHAT: One row = one quiz — its title, subject, category, rules
#       around attempts and time limit, and an optional "must watch
#       this video first" requirement.
# HOW:  required_video links to the videos app's Video model — this
#       app depends on videos, not the other way around.
# WHY:  max_attempts uses choices=ATTEMPT_CHOICES (1 to 5) rather
#       than a free-entry number field, so an instructor can't
#       accidentally set something unreasonable like 500 attempts —
#       leaving it blank means unlimited attempts instead.
# ─────────────────────────────────────────────────────────────
class Quiz(models.Model):
    SUBJECT_CHOICES = [
        ('Math', 'Mathematics'), ('Eng', 'English Language'),
        ('Phy', 'Physics'), ('Chem', 'Chemistry'), ('Bio', 'Biology'),
        ('Agri', 'Agricultural Science'), ('Comp', 'Computer Science'),
        ('TD', 'Technical Drawing'), ('Health', 'Health Science'),
        ('Lit', 'Literature in English'), ('Govt', 'Government'), ('Hist', 'History'),
        ('CRS', 'Christian Religious Studies'), ('Civic', 'Civic Education'), ('Lang', 'Languages'),
        ('Econs', 'Economics'), ('Comm', 'Commerce'), ('Acct', 'Financial Accounting'),
        ('Bus', 'Business Studies'), ('Office', 'Office Practice'), ('Mkt', 'Marketing'),
        ('General', 'General Studies'),
    ]

    CATEGORY_CHOICES = [
        ('exam',      'Exam'),
        ('test',      'Test'),
        ('classwork', 'Classwork'),
    ]

    title       = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    subject     = models.CharField(max_length=50, choices=SUBJECT_CHOICES)

    # Categorises the quiz as an exam, test, or classwork — shown
    # as a badge on each quiz card.
    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES,
        default='classwork',
        help_text="Type of assessment"
    )

    # WHAT: Tracks who created this quiz, used by the instructor filter.
    # WHY:  on_delete=SET_NULL (not CASCADE) means if the creating
    #       instructor's account is deleted, the quiz itself survives
    #       with created_by simply cleared, rather than the quiz —
    #       and every attempt ever made on it — being deleted too.
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name='created_quizzes',
    )

    # WHAT: An optional video that must be fully watched before this
    #       quiz can be attempted.
    required_video = models.ForeignKey(
        Video, null=True, blank=True, on_delete=models.SET_NULL,
        help_text="Students must watch this video before attempting."
    )
    require_video_to_unlock = models.BooleanField(
        default=True,
        help_text="Enforce video-watch requirement."
    )

    created_at   = models.DateTimeField(auto_now_add=True)

    # WHY: A fixed dropdown of 1–5 rather than a free-entry number,
    # so the value stays sensible. Left blank = unlimited attempts.
    ATTEMPT_CHOICES = [(i, str(i)) for i in range(1, 6)]
    max_attempts = models.PositiveIntegerField(
        null=True, blank=True, choices=ATTEMPT_CHOICES,
        help_text="Leave blank for unlimited. Pick 1–5 otherwise."
    )

    time_limit = models.PositiveIntegerField(
        null=True, blank=True,
        help_text="Time limit in minutes (leave blank for no limit)"
    )

    def has_attempts_left(self, user):
        # WHAT: Checks whether this student still has attempts
        #       remaining on this quiz.
        # WHY:  If max_attempts is blank/None, the "if self.max_attempts"
        #       check is False, so this always returns True —
        #       unlimited attempts means there's never a limit to compare against.
        count = QuizAttempt.objects.filter(user=user, quiz=self).count()
        return (count < self.max_attempts) if self.max_attempts else True

    def __str__(self):
        return self.title


# ─────────────────────────────────────────────────────────────
# Question
#
# WHAT: One row = one question belonging to a quiz.
# ─────────────────────────────────────────────────────────────
class Question(models.Model):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='questions')
    text = models.TextField()

    def __str__(self):
        return f"Q{self.id}: {self.text[:50]}…"


# ─────────────────────────────────────────────────────────────
# Choice
#
# WHAT: One row = one answer option belonging to a question.
# HOW:  is_correct marks which choice(s) count as correct when the
#       quiz is graded.
# ─────────────────────────────────────────────────────────────
class Choice(models.Model):
    question   = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='choices')
    text       = models.CharField(max_length=255)
    is_correct = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.text} ({'✓' if self.is_correct else '✗'})"


# ─────────────────────────────────────────────────────────────
# QuizAttempt
#
# WHAT: One row = one full attempt by a student at a quiz —
#       how many they got correct, out of how many total, and the
#       resulting percentage score.
# HOW:  is_best flags whichever attempt is this student's best
#       qualifying attempt for this specific quiz (the qualifying
#       rule and recalculation logic live in views.py and the
#       fix_best_scores management command, not here).
# ─────────────────────────────────────────────────────────────
class QuizAttempt(models.Model):
    user         = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    quiz         = models.ForeignKey(Quiz, on_delete=models.CASCADE)
    correct      = models.PositiveIntegerField()
    total        = models.PositiveIntegerField()
    score        = models.PositiveIntegerField()
    attempted_at = models.DateTimeField(auto_now_add=True)
    is_best      = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.user.username} — {self.quiz.title} — {self.score}%"


# ─────────────────────────────────────────────────────────────
# AttemptAnswer
#
# WHAT: One row = the choice a student picked for one question,
#       within one specific attempt.
# WHY:  selected_choice uses on_delete=SET_NULL (not CASCADE) —
#       if a Choice is later deleted from the quiz (e.g. an
#       instructor edits the question), past AttemptAnswer records
#       aren't deleted along with it; the historical record of "the
#       student picked something" survives even if exactly what
#       they picked is no longer available to look up.
# ─────────────────────────────────────────────────────────────
class AttemptAnswer(models.Model):
    attempt         = models.ForeignKey(QuizAttempt, on_delete=models.CASCADE, related_name='answers')
    question        = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_choice = models.ForeignKey(Choice, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"Attempt {self.attempt.id} — {self.question.text[:30]}…"

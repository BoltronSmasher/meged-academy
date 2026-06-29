# questions/models.py
#
# WHAT: Defines the database tables for the community Q&A feature.
# HOW:  Two tables — Question (the question itself) and Answer
#       (one reply to one question, can have many per question).

from django.db import models
from django.conf import settings


# ─────────────────────────────────────────────────────────────
# Question
#
# WHAT: One row = one question posted by a student or staff member.
# HOW:  author links to whoever posted it; created_at is set
#       automatically the moment the question is first saved.
# ─────────────────────────────────────────────────────────────
class Question(models.Model):
    title = models.CharField(max_length=255)
    content = models.TextField()
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


# ─────────────────────────────────────────────────────────────
# Answer
#
# WHAT: One row = one reply to one question.
# HOW:  related_name='answers' is what allows code elsewhere in the
#       project to write question.answers.all() or
#       question.answers.count() to get every Answer linked to a
#       given Question, instead of the default, less readable
#       answer_set name Django would otherwise generate.
# ─────────────────────────────────────────────────────────────
class Answer(models.Model):
    question = models.ForeignKey(Question, related_name='answers', on_delete=models.CASCADE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Answer by {self.user.username} on {self.question.title}"

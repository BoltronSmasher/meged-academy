# notifications/models.py
#
# WHAT: One table — Notification. A row is created whenever
#       something happens that a student should be told about
#       (new assignment posted, question answered, grade released,
#       and so on), and shows up as a bell-icon dropdown item until
#       read or dismissed.

from django.db import models
from django.conf import settings


class Notification(models.Model):
    # WHAT: The fixed set of notification categories. Each pairs an
    #       emoji with a label purely for display in the dropdown —
    #       notif_type itself is what views/templates branch on.
    TYPE_CHOICES = [
        ('question',     '💬 New Question'),
        ('answer',       '✅ New Answer'),
        ('announcement', '📢 Announcement'),
        ('assignment',   '📝 New Assignment'),
        ('quiz',         '🧠 New Quiz'),
        ('material',     '📚 New Material'),
        ('grade',        '🎯 Grade Posted'),
        ('general',      '🔔 General'),
    ]

    user       = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications'
    )
    notif_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='general')
    message    = models.TextField()

    # WHAT: Where clicking the notification should take the student.
    # WHY:  A plain CharField rather than a ForeignKey to the target
    #       object (Assignment, Quiz, etc.) — a notification can
    #       point to any of several unrelated models, and a single
    #       generic FK would need a content type for every one of
    #       them. The trade-off is that this field has no built-in
    #       constraint keeping it in sync if the target object is
    #       later deleted — see context_processors.py, which checks
    #       for and purges exactly that case before each page render.
    link       = models.CharField(max_length=300, blank=True)
    is_read    = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Newest first — matches how the dropdown and any future
        # notifications page are meant to read.
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.notif_type}] {self.user.username}: {self.message[:50]}"
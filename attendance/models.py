# attendance/models.py
# ─────────────────────────────────────────────────────────────────
#  The existing Attendance model already has:
#    user  = ForeignKey(User, ...)
#    date  = DateField(auto_now_add=True) or DateField()
#
#  We add one optional field: marked_at (DateTime) so the detail
#  view can show the time the student was marked present.
#
#  If you'd rather not migrate, marked_at is checked with
#  {% if record.marked_at %} in the template — it simply won't
#  show the time if the field doesn't exist.
# ─────────────────────────────────────────────────────────────────

from django.db import models
from django.conf import settings
from django.utils import timezone


class Attendance(models.Model):
    user      = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    date      = models.DateField(default=timezone.localdate)

    # ↓ Optional — stores exact time of marking.
    #   If you already have an Attendance model without this field,
    #   run: python manage.py makemigrations attendance && python manage.py migrate
    marked_at = models.DateTimeField(null=True, blank=True, auto_now_add=False)

    class Meta:
        unique_together = ('user', 'date')
        ordering = ['-date']

    def save(self, *args, **kwargs):
        # Auto-set marked_at on first save
        if not self.pk and not self.marked_at:
            self.marked_at = timezone.now()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.user.username} — {self.date}"
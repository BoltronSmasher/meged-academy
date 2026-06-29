# announcements/models.py
#
# WHAT: Defines the database tables for the Announcements feature.
# HOW:  Two tables — Announcement (the announcements themselves) and
#       AnnouncementRead (tracks which student has read which one).
# NOTE: After changing this file, run:
#         python manage.py makemigrations announcements
#         python manage.py migrate

from django.db import models
from django.conf import settings


# ─────────────────────────────────────────────────────────────
# Announcement
#
# WHAT: One row = one announcement. Stores its title, message,
#       who posted it, its category, and when it was created/updated.
# HOW:  posted_by links to a User but is allowed to be empty
#       (null=True, blank=True). category is restricted to a fixed
#       list (CATEGORY_CHOICES) instead of free text.
# WHY:  Making posted_by optional means an announcement is not lost
#       if the poster's account is later deleted. Restricting category
#       to a fixed list keeps filtering reliable — there's no risk of
#       typos like "Acadmic" creating a category that never matches.
# ─────────────────────────────────────────────────────────────
class Announcement(models.Model):

    CATEGORY_CHOICES = [
        ('general',  'General'),
        ('academic', 'Academic'),
        ('admin',    'Admin'),
        ('events',   'Events'),
        ('alert',    'Alert'),
    ]

    title      = models.CharField(max_length=255)
    message    = models.TextField()
    posted_by  = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True, blank=True,
        on_delete=models.CASCADE,
        related_name='announcement_set',
    )
    category   = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES,
        default='general',
        help_text="Categorise this announcement for easier filtering",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def get_category_display_label(self):
        # WHAT: Converts a stored code (e.g. "academic") into its
        #       readable label (e.g. "Academic").
        # NOTE: Falls back to the raw code if it's somehow missing
        #       from CATEGORY_CHOICES, so this never crashes.
        return dict(self.CATEGORY_CHOICES).get(self.category, self.category)


# ─────────────────────────────────────────────────────────────
# AnnouncementRead
#
# WHAT: One row = one student has read one announcement.
# HOW:  No row for a student/announcement pair means that student
#       has not read it. unique_together stops a duplicate row
#       being created for the same student and same announcement.
# WHY:  This is far simpler than adding an "is_read" field directly
#       on Announcement, which would need a separate value per
#       student rather than one shared value for everyone.
# ─────────────────────────────────────────────────────────────
class AnnouncementRead(models.Model):
    user         = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    announcement = models.ForeignKey(Announcement, on_delete=models.CASCADE)
    read_at      = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "announcement")
        ordering        = ['-read_at']

    def __str__(self):
        return f"{self.user} read {self.announcement}"

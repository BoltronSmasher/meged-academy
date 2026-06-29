# videos/models.py
#
# WHAT: Two tables — Video (the uploaded lesson) and VideoView (one
#       row per student per video, tracking watch progress).

import os
from django.db import models
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.storage import FileSystemStorage

User = get_user_model()

# WHAT: A separate storage pointed at PROTECTED_MEDIA_ROOT rather
#       than the default MEDIA_ROOT.
# WHY:  Video files are only meant to be reachable through
#       stream_video (which checks login + role first) — saving
#       them under the normal MEDIA_ROOT would put them at a
#       guessable /media/ URL, which the project's root urls.py
#       already blocks outright for academic_materials but isn't
#       set up to serve protected_media videos directly either way.
protected_storage = FileSystemStorage(location=settings.PROTECTED_MEDIA_ROOT)

def video_upload_path(instance, filename):
    # Flat videos/ subfolder under protected_storage's root — no
    # per-subject or per-instructor subfolders, since the database
    # already tracks that metadata and the filename alone doesn't
    # need to encode it.
    return os.path.join("videos", filename)

class Video(models.Model):
    SUBJECT_CHOICES = [
        ('Math', 'Mathematics'), ('Eng', 'English Language'), ('Phy', 'Physics'),
        ('Chem', 'Chemistry'), ('Bio', 'Biology'), ('Agri', 'Agricultural Science'),
        ('Comp', 'Computer Science'), ('TD', 'Technical Drawing'), ('Health', 'Health Science'),
        ('Lit', 'Literature in English'), ('Govt', 'Government'), ('Hist', 'History'),
        ('CRS', 'Christian Religious Studies'), ('Civic', 'Civic Education'), ('Lang', 'Languages'),
        ('Econs', 'Economics'), ('Comm', 'Commerce'), ('Acct', 'Financial Accounting'),
        ('Bus', 'Business Studies'), ('Office', 'Office Practice'), ('Mkt', 'Marketing'),
        ('General', 'General Studies'),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    subject = models.CharField(max_length=50, choices=SUBJECT_CHOICES)
    video_file = models.FileField(
            upload_to=video_upload_path,
            storage=protected_storage
    )
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

    def get_file_size(self):
        # WHAT: Human-readable file size for the detail page meta strip.
        # WHY:  Bare except — the underlying storage call can fail
        #       in more than one way (file moved/deleted on disk,
        #       storage backend error), and none of those should
        #       crash the page over a cosmetic size label; "Unknown"
        #       is shown instead.
        try:
            size_bytes = self.video_file.size
            if size_bytes < 1024:
                return f"{size_bytes} B"
            elif size_bytes < 1024 * 1024:
                return f"{size_bytes / 1024:.1f} KB"
            else:
                return f"{size_bytes / (1024 * 1024):.1f} MB"
        except:
            return "Unknown"


class VideoView(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    video = models.ForeignKey(Video, on_delete=models.CASCADE)
    viewed_at = models.DateTimeField(auto_now_add=True)
    fully_watched = models.BooleanField(default=False)
    progress = models.FloatField(default=0.0)

    class Meta:
        # One row per student per video — get_or_create() in views.py
        # relies on this to mean "first time watching" vs "resuming",
        # rather than ever creating a second progress record.
        unique_together = ('user', 'video')

    def __str__(self):
        status = "fully watched" if self.fully_watched else "viewed"
        return f"{self.user.username} {status} {self.video.title}"

# users/models.py
#
# WHAT: Defines the custom user model used throughout the entire
#       project, replacing Django's default User model.

from django.contrib.auth.models import AbstractUser
from django.db import models


# ─────────────────────────────────────────────────────────────
# CustomUser
#
# WHAT: Extends Django's built-in user model with two extra
#       fields — role (student or admin) and a profile picture.
# HOW:  AbstractUser already provides username, password, email,
#       first_name, last_name, is_staff, date_joined, etc. — this
#       class only adds what's specific to this project on top of
#       all of that.
# WHY:  This must be set as AUTH_USER_MODEL in settings.py BEFORE
#       the first migration is ever run — every other app in the
#       project (announcements, quiz, materials, etc.) references
#       settings.AUTH_USER_MODEL for its ForeignKeys rather than
#       Django's default User, which is what allows role and
#       profile_image to be available everywhere a user is referenced.
# ─────────────────────────────────────────────────────────────
class CustomUser(AbstractUser):
    ROLE_CHOICES = (
        ('student', 'Student'),
        ('admin', 'Admin'),
    )

    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='student')
    profile_image = models.ImageField(upload_to='profile_pics/', blank=True, null=True)

    def __str__(self):
        return self.username

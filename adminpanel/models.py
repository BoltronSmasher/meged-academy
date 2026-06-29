# adminpanel/models.py
#
# WHAT: Model file for the adminpanel app.
# NOTE: This app has no models of its own — it is a pure dashboard
#       that reads data from every other app's models (announcements,
#       materials, videos, quiz, questions, assignments, attendance)
#       and displays aggregated statistics.
#       If a future feature requires storing dashboard-specific data
#       (e.g. saved widget preferences or admin activity logs), add
#       those models here and run makemigrations + migrate.

from django.db import models

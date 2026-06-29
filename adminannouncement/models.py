# adminannouncement/models.py
#
# WHAT: No models of its own — re-exports Announcement from the
#       announcements app so admin views/forms here can import it
#       from a local, app-relative path.
# WHY:  Announcements are created here but read by students on the
#       frontend — keeping one Announcement model in the
#       announcements app, rather than a separate admin-side copy,
#       avoids two tables drifting out of sync.

from announcements.models import Announcement

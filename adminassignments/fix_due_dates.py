# One-off data-repair script — NOT part of the running app.
#
# WHAT: Walks every Assignment and makes sure due_date is stored
#       correctly in UTC.
# WHY:  Before AssignmentAdminForm.clean_due_date() normalised new
#       due dates to UTC (see adminassignments/forms.py), some
#       assignments were saved with either a naive datetime or a
#       Lagos-local time mistakenly stored as if it were UTC. This
#       script was run once to repair the existing rows; it isn't
#       wired into any view or management command and doesn't need
#       to run again unless old bad data resurfaces.
#
# HOW:  Two repair cases:
#   1. Naive datetime (no tzinfo) — assumed to be Africa/Lagos
#      local time, converted to UTC.
#   2. Aware datetime already tagged UTC, but only shifted if the
#      Lagos-vs-UTC reinterpretation is off by exactly 1 hour — a
#      narrow check so a date that's correctly stored isn't
#      accidentally shifted by this script.
#
# Usage: run from the Django shell (`python manage.py shell`) with
# this pasted in, or as a one-off management command.

from assignments.models import Assignment
from django.utils import timezone

try:
    from zoneinfo import ZoneInfo  # Python 3.9+
except ImportError:
    from pytz import timezone as ptz_timezone
    ZoneInfo = None


LOCAL_TZ_NAME = 'Africa/Lagos'
if ZoneInfo:
    local_tz = ZoneInfo(LOCAL_TZ_NAME)
    utc_tz = ZoneInfo('UTC')
else:
    local_tz = ptz_timezone(LOCAL_TZ_NAME)
    utc_tz = ptz_timezone('UTC')


count_naive = 0
count_aware = 0

for assignment in Assignment.objects.all():
    due = assignment.due_date
    if due is None:
        continue

    if timezone.is_naive(due):
        # Case 1 — treat the naive value as Lagos local time.
        if ZoneInfo:
            local_dt = due.replace(tzinfo=local_tz)
            correct_utc = local_dt.astimezone(utc_tz)
        else:
            local_dt = local_tz.localize(due)
            correct_utc = local_dt.astimezone(utc_tz)
        assignment.due_date = correct_utc
        assignment.save()
        count_naive += 1

    elif due.tzinfo and str(due.tzinfo) == "UTC":
        # Case 2 — re-interpret the stored clock time as Lagos
        # local and see where that lands in UTC. Only apply the
        # correction if the gap is exactly 1 hour (Lagos is UTC+1) —
        # any other gap means this row wasn't actually affected by
        # the bug, so it's left untouched rather than guessed at.
        local_dt = due.replace(tzinfo=None)
        lagos_dt = local_dt.replace(tzinfo=local_tz)
        correct_utc = lagos_dt.astimezone(utc_tz)
        if abs((due - correct_utc).total_seconds()) == 3600:
            assignment.due_date = correct_utc
            assignment.save()
            count_aware += 1


print(f"Fixed {count_naive} assignments with naive due dates to UTC.")
print(f"Shifted {count_aware} assignments with misinterpreted UTC to correct UTC.")

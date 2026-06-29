# adminassignments/forms.py

import os
import datetime

from django import forms
from django.utils import timezone as dj_timezone
from assignments.models import Assignment

try:
    from zoneinfo import ZoneInfo
except ImportError:
    from pytz import timezone as ptz_timezone
    ZoneInfo = None


# NOTE: ALLOWED_EXTENSIONS includes .pdf, but the "Accepted formats"
#       notice in create_assignment.html / edit_assignment.html
#       explicitly says "No images, PDFs, or executables" — the
#       template text and this validation list disagree. Worth
#       deciding which one is actually correct and fixing the other
#       before the defense, in case a PDF upload is tested live.
ALLOWED_EXTENSIONS = {
    '.pdf',
    '.doc',  '.docx',         # Word
    '.xls',  '.xlsx',         # Excel
    '.ppt',  '.pptx',         # PowerPoint
    '.mdb',  '.accdb',        # Access
    '.odt',  '.ods',  '.odp', # LibreOffice
}

ALLOWED_DESCRIPTION = (
    "PDF, Word (.doc/.docx), Excel (.xls/.xlsx), "
    "PowerPoint (.ppt/.pptx), or Access (.mdb/.accdb)"
)


class AssignmentAdminForm(forms.ModelForm):
    due_date = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}),
        required=True,
        help_text="Select date/time in your local timezone (Africa/Lagos)"
    )

    class Meta:
        model  = Assignment
        fields = ["title", "description", "subject", "due_date", "file"]
        widgets = {
            # forms.FileInput rather than the default
            # ClearableFileInput — Django's ClearableFileInput
            # always renders its own "Currently: <file> | Clear"
            # row, which doesn't fit this form's custom drop-zone
            # markup (handled instead in the templates + scripts.js).
            # FileInput renders only the bare <input type="file">.
            'file': forms.FileInput(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # file is already optional on the model, but ModelForm can
        # still mark it required when editing an existing instance —
        # forced False here so leaving it blank on edit keeps the
        # existing file rather than failing validation.
        self.fields['file'].required = False

    def clean_due_date(self):
        # WHAT: Normalises due_date to UTC before it's saved.
        # WHY:  The datetime-local input has no timezone of its
        #       own — the browser just submits a plain "YYYY-MM-DD
        #       HH:MM" string, which Django parses as naive. Without
        #       this step, that naive value would be stored as if
        #       it were already UTC, putting every due date an hour
        #       off from what the admin actually typed (see
        #       fix_due_dates.py, the one-off script written to
        #       repair assignments saved before this fix existed).
        data     = self.cleaned_data["due_date"]
        ADMIN_TZ = "Africa/Lagos"
        utc      = datetime.timezone.utc

        if dj_timezone.is_naive(data):
            if ZoneInfo:
                return data.replace(tzinfo=ZoneInfo(ADMIN_TZ)).astimezone(utc)
            else:
                local_tz = ptz_timezone(ADMIN_TZ)
                return local_tz.localize(data).astimezone(utc)

        return data.astimezone(utc)

    def clean_file(self):
        uploaded = self.cleaned_data.get("file")

        if not uploaded or not hasattr(uploaded, 'name'):
            return uploaded

        ext = os.path.splitext(uploaded.name.lower())[1]
        if ext not in ALLOWED_EXTENSIONS:
            raise forms.ValidationError(
                f'"{uploaded.name}" cannot be uploaded. '
                f'Only {ALLOWED_DESCRIPTION} files are accepted.'
            )
        return uploaded

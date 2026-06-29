# assignments/forms.py
#
# WHAT: The form students use to submit (or re-submit) an answer
#       to an assignment — a file, a text answer, or both.
# HOW:  Only PDF and Microsoft Office file types are accepted
#       (no images, no executables, no APKs).
# WHY:  Screenshots and photos are not proper academic submissions.
#       Students should convert handwritten or photographed work
#       to PDF, which preserves the content as a real document.
#       Accepting arbitrary images would create clutter and make
#       grading harder.

import os
from django import forms
from django.utils import timezone
from .models import Submission


# WHAT: The complete list of file extensions this form will accept.
ALLOWED_EXTENSIONS = {
    '.pdf',                  # PDF
    '.doc',  '.docx',        # Word
    '.xls',  '.xlsx',        # Excel
    '.ppt',  '.pptx',        # PowerPoint
    '.odt',  '.ods', '.odp', # LibreOffice (optional — remove if not needed)
}

# WHAT: Human-readable version of ALLOWED_EXTENSIONS, shown in
#       error messages and hints so students see plain file names
#       like "Word (.doc/.docx)" rather than raw extensions.
ALLOWED_DESCRIPTION = "PDF, Word (.doc/.docx), Excel (.xls/.xlsx), or PowerPoint (.ppt/.pptx)"


# ─────────────────────────────────────────────────────────────
# SubmissionForm
#
# WHAT: A ModelForm tied to the Submission model, covering just
#       the two fields a student fills in: file and text_answer.
# HOW:  assignment and existing_submission are passed in manually
#       when the form is created (in views.py) rather than being
#       form fields themselves — they're needed for validation
#       (deadline check, already-graded check) but aren't something
#       the student fills in or edits.
# ─────────────────────────────────────────────────────────────
class SubmissionForm(forms.ModelForm):
    class Meta:
        model  = Submission
        fields = ["file", "text_answer"]
        widgets = {
            "text_answer": forms.Textarea(
                attrs={"rows": 5, "placeholder": "Write your answer here..."}
            ),
            "file": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }

    def __init__(self, *args, **kwargs):
        self.assignment          = kwargs.pop("assignment", None)
        self.existing_submission = kwargs.pop("existing_submission", None)
        super().__init__(*args, **kwargs)

        # WHAT: Swaps in a custom template for the file input and
        #       removes Django's default "Clear" checkbox label.
        # WHY:  Django's default file widget shows a "Currently:
        #       <file> | Clear" line that looks out of place next
        #       to this app's drag-and-drop drop zone. The custom
        #       template (custom_file_input.html) controls exactly
        #       what's shown instead.
        if "file" in self.fields:
            widget = self.fields["file"].widget
            if isinstance(widget, forms.ClearableFileInput):
                widget.clear_checkbox_label = ""
                widget.template_name = "widgets/custom_file_input.html"

    def clean_file(self):
        # WHAT: Rejects any uploaded file whose extension is not
        #       in ALLOWED_EXTENSIONS.
        # HOW:  Checks the file's extension (the part after the
        #       dot in its name), not its MIME type.
        # WHY:  MIME types can be spoofed or reported inconsistently
        #       depending on the operating system, especially for
        #       Microsoft Office files — checking the extension is
        #       simpler and more reliable here.
        uploaded = self.cleaned_data.get("file")
        if not uploaded:
            return uploaded  # optional field — the "must provide something" check is in clean()

        ext = os.path.splitext(uploaded.name.lower())[1]

        if ext not in ALLOWED_EXTENSIONS:
            raise forms.ValidationError(
                f"'{uploaded.name}' cannot be uploaded. "
                f"Only {ALLOWED_DESCRIPTION} files are accepted. "
                f"Please convert your work to one of these formats and try again."
            )

        return uploaded

    def clean(self):
        # WHAT: Runs three checks that depend on more than one
        #       field, or on data outside the form itself (the
        #       assignment's deadline, the existing submission's
        #       grade status).
        # HOW:  Each failed check raises a ValidationError, which
        #       Django displays as a non-field error at the top
        #       of the form.
        # WHY:  These checks can't live in clean_file() alone
        #       because they depend on text_answer too (the
        #       "at least one of file/text" rule), or on data
        #       that isn't a form field at all (the deadline,
        #       the grade).
        cleaned_data = super().clean()
        file         = cleaned_data.get("file")
        text_answer  = cleaned_data.get("text_answer", "").strip()

        if not self.assignment:
            return cleaned_data

        if self.assignment.due_date_aware < timezone.now():
            raise forms.ValidationError(
                "⏰ The deadline has passed. You can no longer submit or edit this assignment."
            )

        if self.existing_submission and self.existing_submission.grade is not None:
            raise forms.ValidationError(
                "🔒 This submission has already been graded — editing is not allowed."
            )

        if not file and not text_answer:
            raise forms.ValidationError(
                "⚠️ You must provide either a file or a text answer."
            )

        return cleaned_data

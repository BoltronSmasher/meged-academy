# adminvideos/forms.py
#
# WHAT: The single form used by both the upload and edit video views.
# HOW:  A standard ModelForm over the Video model, extended with a
#       custom clean method that validates the uploaded file's extension.
# WHY:  Django's FileField does not restrict accepted file types by
#       default — any file can be submitted. The clean_video_file method
#       adds an explicit allowlist so that only browser-playable video
#       formats reach the file system, preventing non-video files from
#       being stored and served through the streaming view.
# NOTE: Extension checking (video.name.lower().endswith(ext)) is a
#       first-line defence suitable for an admin-only form. It relies on
#       the file's stated name, which a determined admin could spoof.
#       For public-facing uploads, MIME-type sniffing of the file content
#       would be a stronger alternative.

from django import forms
from videos.models import Video


# ─────────────────────────────────────────────────────────────
# AdminVideoForm
#
# WHAT: Handles both uploading a new video and editing an existing one.
#       Exposes title, description, subject, and the video file itself.
# HOW:  When used for editing (AdminVideoForm(instance=video)), Django
#       pre-populates all text fields. The file field is left blank —
#       the admin only needs to supply a new file if they want to
#       replace the existing one.
# WHY:  uploaded_by is intentionally excluded from the fields list.
#       It is set programmatically in upload_video_admin (to request.user)
#       and never touched in edit_video_admin, so an admin cannot
#       accidentally or deliberately change a video's attribution through
#       this form.
# ─────────────────────────────────────────────────────────────
class AdminVideoForm(forms.ModelForm):
    class Meta:
        model  = Video
        fields = ['title', 'description', 'subject', 'video_file']

    def clean_video_file(self):
        # WHAT: Validates that the uploaded file has an accepted video extension.
        # HOW:  Checks the filename's suffix against a fixed allowlist.
        #       The check is only run when a file was actually submitted —
        #       on the edit form, leaving the file field blank is valid
        #       (it means "keep the existing file").
        # WHY:  Restricting to MP4, WebM, and Ogg ensures the browser's
        #       <video> element can play anything stored in the media library
        #       without needing a plugin or codec.
        video = self.cleaned_data.get('video_file')
        if video:
            allowed_extensions = ['.mp4', '.webm', '.ogv']
            if not any(video.name.lower().endswith(ext) for ext in allowed_extensions):
                raise forms.ValidationError(
                    "Only MP4, WebM, and Ogg video files are allowed (.mp4, .webm, .ogv)."
                )
        return video

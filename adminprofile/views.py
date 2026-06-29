# adminprofile/views.py
#
# WHAT: Single view — the admin's own profile page, handling three
#       independent POST actions (edit info, update photo, change
#       password) through one URL via an action= hidden field.
# HOW:  All three forms are instantiated on every request, but only
#       the one matching the submitted action= value is rebound to
#       POST data and validated — the others stay as fresh instances
#       and re-render without errors regardless of which form was
#       submitted.

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth import update_session_auth_hash
from django.contrib import messages

from .forms import AdminProfileEditForm, AdminPhotoForm, AdminPasswordChangeForm


def is_admin(user):
    """Gate — staff only, no anonymous access."""
    return user.is_authenticated and user.is_staff


@user_passes_test(is_admin)
def admin_profile(request):
    user = request.user

    # WHAT: Collects content-contribution stats to display on the
    #       profile hero (assignments posted, materials uploaded, etc).
    # HOW:  Each import is wrapped in try/except so a missing or
    #       misconfigured app (e.g. if the quiz app isn't installed)
    #       doesn't crash the profile page — it just shows 0.
    stats = {}

    try:
        from assignments.models import Assignment, Submission
        stats['assignments_posted'] = Assignment.objects.filter(posted_by=user).count()
        stats['total_submissions']  = Submission.objects.filter(
            assignment__posted_by=user
        ).count()
    except Exception:
        stats['assignments_posted'] = 0
        stats['total_submissions']  = 0

    try:
        from materials.models import AcademicMaterial
        stats['materials_uploaded'] = AcademicMaterial.objects.filter(uploaded_by=user).count()
    except Exception:
        stats['materials_uploaded'] = 0

    try:
        from videos.models import Video
        stats['videos_uploaded'] = Video.objects.filter(uploaded_by=user).count()
    except Exception:
        stats['videos_uploaded'] = 0

    try:
        from announcements.models import Announcement
        stats['announcements_posted'] = Announcement.objects.filter(posted_by=user).count()
    except Exception:
        stats['announcements_posted'] = 0

    try:
        from questions.models import Answer
        stats['questions_answered'] = Answer.objects.filter(user=user).count()
    except Exception:
        stats['questions_answered'] = 0

    edit_form  = AdminProfileEditForm(instance=user)
    photo_form = AdminPhotoForm(instance=user)
    pw_form    = AdminPasswordChangeForm(user=user)

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'edit_profile':
            edit_form = AdminProfileEditForm(request.POST, instance=user)
            if edit_form.is_valid():
                edit_form.save()
                messages.success(request, 'Profile updated successfully.')
                return redirect('adminprofile:admin_profile')

        elif action == 'update_photo':
            if request.POST.get('remove_photo') == '1':
                # "Remove photo" button sets the hidden remove_photo=1
                # field and submits — the view deletes the file from
                # storage before clearing the field, rather than just
                # nulling the DB column and leaving the file on disk.
                if user.profile_image:
                    try:
                        user.profile_image.delete(save=False)
                    except Exception:
                        pass
                    user.profile_image = None
                    user.save()
                messages.success(request, 'Profile photo removed.')
                return redirect('adminprofile:admin_profile')

            photo_form = AdminPhotoForm(request.POST, request.FILES, instance=user)
            if photo_form.is_valid():
                photo_form.save()
                messages.success(request, 'Profile photo updated.')
                return redirect('adminprofile:admin_profile')

        elif action == 'change_password':
            pw_form = AdminPasswordChangeForm(user=user, data=request.POST)
            if pw_form.is_valid():
                pw_form.save()
                # WHY: update_session_auth_hash() re-signs the session
                # with the new password hash so the admin isn't logged
                # out immediately after changing their own password —
                # Django invalidates sessions whose hash doesn't match
                # the stored password hash by default.
                update_session_auth_hash(request, user)
                messages.success(request, 'Password changed successfully.')
                return redirect('adminprofile:admin_profile')

    return render(request, 'adminprofile/admin_profile.html', {
        'edit_form':  edit_form,
        'photo_form': photo_form,
        'pw_form':    pw_form,
        'stats':      stats,
    })

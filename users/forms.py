# users/forms.py
#
# WHAT: Four forms covering registration, profile picture upload,
#       password change, and profile info editing.

from django import forms
from django.contrib.auth.forms import UserCreationForm, PasswordChangeForm
from .models import CustomUser


# ─────────────────────────────────────────────────────────────
# CustomUserCreationForm
#
# WHAT: The signup form — extends Django's built-in
#       UserCreationForm (which already handles username and the
#       two password fields, including matching them) with
#       first_name, last_name, and this project's custom fields.
# HOW:  first_name/last_name are redeclared here as required=True,
#       since AbstractUser's defaults make them optional — this
#       form makes them mandatory for every new student account.
# ─────────────────────────────────────────────────────────────
class CustomUserCreationForm(UserCreationForm):
    first_name = forms.CharField(
        max_length=30,
        required=True,
        widget=forms.TextInput(attrs={'placeholder': 'First name'}),
    )
    last_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={'placeholder': 'Last name'}),
    )

    class Meta:
        model  = CustomUser
        fields = ['first_name', 'last_name', 'username', 'email', 'role', 'password1', 'password2']


# ─────────────────────────────────────────────────────────────
# ProfileImageForm
#
# WHAT: Handles uploading/replacing a profile picture.
# HOW:  clean_profile_image() runs Django's standard form
#       validation pipeline — it's called automatically whenever
#       the form's .is_valid() is checked, no need to call it manually.
# ─────────────────────────────────────────────────────────────
class ProfileImageForm(forms.ModelForm):
    class Meta:
        model   = CustomUser
        fields  = ['profile_image']
        widgets = {
            'profile_image': forms.FileInput(attrs={'class': 'form-control'})
        }

    def clean_profile_image(self):
        image = self.cleaned_data.get('profile_image')

        # WHY: hasattr(image, 'size') distinguishes "no new file was
        # uploaded this time" from "a file was uploaded" — if the
        # student didn't pick a new file, image may just be the
        # existing CustomUser.profile_image value rather than a
        # fresh upload, which doesn't need re-validating.
        if not image or not hasattr(image, 'size'):
            return image

        # ── 2 MB size limit ──────────────────────────────────────────────────
        max_bytes = 2 * 1024 * 1024   # 2 097 152 bytes
        if image.size > max_bytes:
            size_mb = image.size / (1024 * 1024)
            raise forms.ValidationError(
                f'Image is too large ({size_mb:.1f} MB). '
                f'Please upload an image under 2 MB.'
            )

        # ── Allowed types ────────────────────────────────────────────────────
        # WHY: content_type comes from the browser/upload itself, so
        # it's checked defensively with getattr() and only enforced
        # if it's actually present — this avoids rejecting a
        # legitimate upload just because content_type happened to be
        # missing for some reason.
        allowed_types = {'image/jpeg', 'image/png', 'image/webp'}
        content_type  = getattr(image, 'content_type', '')
        if content_type and content_type not in allowed_types:
            raise forms.ValidationError(
                f'"{image.name}" is not a supported image type. '
                f'Please upload a PNG, JPG, or WebP file.'
            )

        return image


# ─────────────────────────────────────────────────────────────
# CustomPasswordChangeForm
#
# WHAT: The "Change Password" form — extends Django's built-in
#       PasswordChangeForm, which already handles verifying the old
#       password and validating/matching the two new password fields.
# HOW:  The three fields are redeclared here purely to attach the
#       'form-control' CSS class to each one — the actual validation
#       logic (correct old password, matching new passwords, password
#       strength rules) is all inherited from PasswordChangeForm
#       unchanged.
# ─────────────────────────────────────────────────────────────
class CustomPasswordChangeForm(PasswordChangeForm):
    old_password  = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control'}))
    new_password1 = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control'}))
    new_password2 = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control'}))


# ─────────────────────────────────────────────────────────────
# ProfileEditForm
#
# WHAT: Lets a logged-in student edit their first name, last name,
#       and email from the profile page.
# WHY:  Deliberately excludes username and role — a student can
#       update their personal details but not rename their own
#       account or change their own role/permissions through this form.
# ─────────────────────────────────────────────────────────────
class ProfileEditForm(forms.ModelForm):
    """Lets a student edit their first name, last name and email."""
    class Meta:
        model   = CustomUser
        fields  = ['first_name', 'last_name', 'email']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'pw-input', 'placeholder': 'First name'}),
            'last_name':  forms.TextInput(attrs={'class': 'pw-input', 'placeholder': 'Last name'}),
            'email':      forms.EmailInput(attrs={'class': 'pw-input', 'placeholder': 'your@email.com'}),
        }

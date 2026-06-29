# adminprofile/forms.py

import os
from django import forms
from django.contrib.auth import get_user_model, password_validation
from django.core.exceptions import ValidationError

User = get_user_model()

ALLOWED_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}


class AdminProfileEditForm(forms.ModelForm):
    """
    Covers first name, last name, and email only.
    Username is deliberately excluded — shown as read-only in the
    template with a "locked" tag to make clear it can't be changed
    here (changing a username has implications across foreign keys
    and authentication that warrant a separate admin action).
    """

    class Meta:
        model  = User
        fields = ['first_name', 'last_name', 'email']
        widgets = {
            'first_name': forms.TextInput(attrs={
                'class': 'ap-input', 'placeholder': 'First name',
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'ap-input', 'placeholder': 'Last name',
            }),
            'email': forms.EmailInput(attrs={
                'class': 'ap-input', 'placeholder': 'your@email.com',
            }),
        }


class AdminPhotoForm(forms.ModelForm):
    """
    Profile photo upload — PNG / JPG / WebP only, max 2 MB.
    Uses plain FileInput (not ClearableFileInput) for the same
    reason as the assignment and video forms: no need for Django's
    default "Currently: … ☐ Clear" row, since the Remove button
    in the template handles deletion directly (see views.py).
    """

    class Meta:
        model   = User
        fields  = ['profile_image']
        widgets = {
            'profile_image': forms.FileInput(attrs={
                'class': 'ap-file-input', 'accept': 'image/*',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['profile_image'].required = False

    def clean_profile_image(self):
        img = self.cleaned_data.get('profile_image')
        if not img or not hasattr(img, 'name'):
            return img
        ext = os.path.splitext(img.name.lower())[1]
        if ext not in ALLOWED_IMAGE_EXTENSIONS:
            raise ValidationError(
                f'"{img.name}" is not allowed. Upload a PNG, JPG, or WebP image.'
            )
        if img.size > 2 * 1024 * 1024:
            raise ValidationError('Image must be under 2 MB.')
        return img


class AdminPasswordChangeForm(forms.Form):
    """
    Custom password change form — not Django's built-in
    PasswordChangeForm, since that one's field/label styling is
    harder to override for this page's look. Validates the current
    password, checks the two new-password fields match, then runs
    Django's password validators (length, commonality, etc.) before
    accepting.
    """

    old_password = forms.CharField(
        label='Current Password',
        widget=forms.PasswordInput(attrs={
            'class': 'ap-input', 'placeholder': '••••••••',
        }),
    )
    new_password1 = forms.CharField(
        label='New Password',
        widget=forms.PasswordInput(attrs={
            'class': 'ap-input', 'placeholder': '••••••••', 'id': 'newPw',
        }),
    )
    new_password2 = forms.CharField(
        label='Confirm New Password',
        widget=forms.PasswordInput(attrs={
            'class': 'ap-input', 'placeholder': '••••••••', 'id': 'confirmPw',
        }),
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_old_password(self):
        old = self.cleaned_data.get('old_password')
        if not self.user.check_password(old):
            raise ValidationError('Your current password is incorrect.')
        return old

    def clean(self):
        data = super().clean()
        pw1  = data.get('new_password1')
        pw2  = data.get('new_password2')
        if pw1 and pw2 and pw1 != pw2:
            self.add_error('new_password2', 'Passwords do not match.')
        if pw1:
            try:
                password_validation.validate_password(pw1, self.user)
            except ValidationError as e:
                self.add_error('new_password1', e)
        return data

    def save(self):
        self.user.set_password(self.cleaned_data['new_password1'])
        self.user.save()
        return self.user

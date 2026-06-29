# adminannouncement/forms.py

from django import forms
from announcements.models import Announcement


class AnnouncementForm(forms.ModelForm):
    """
    Used for both create and edit — edit_announcement passes
    instance=ann, create_announcement doesn't, otherwise identical.
    """

    class Meta:
        model  = Announcement
        fields = ['title', 'message', 'category']
        widgets = {
            'title': forms.TextInput(attrs={
                'class':       'ann-form-input',
                'placeholder': 'Announcement title…',
            }),
            'message': forms.Textarea(attrs={
                'class':       'ann-form-textarea',
                'rows':        5,
                'placeholder': 'Write the full announcement text here…',
            }),
            # category choices come straight from
            # Announcement.CATEGORY_CHOICES on the model — no
            # separate list to keep in sync here.
            'category': forms.Select(attrs={
                'class': 'ann-form-select',
            }),
        }
        labels = {
            'category': 'Category',
        }

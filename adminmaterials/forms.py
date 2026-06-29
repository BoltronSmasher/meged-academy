# adminmaterials/forms.py

import os
from django import forms
from materials.models import AcademicMaterial

# Permitted extensions for uploads
ALLOWED_EXTENSIONS = {
    '.pdf',
    '.doc', '.docx',          # Word
    '.xls', '.xlsx',          # Excel
    '.ppt', '.pptx',          # PowerPoint
    '.odt', '.ods', '.odp',   # LibreOffice
}

ALLOWED_DESCRIPTION = "PDF, Word (.doc/.docx), Excel (.xls/.xlsx), PowerPoint (.ppt/.pptx)"


class AdminMaterialForm(forms.ModelForm):
    class Meta:
        model  = AcademicMaterial
        fields = ['title', 'description', 'subject', 'file']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'mat-form-input',
                'placeholder': 'Material title…',
            }),
            'description': forms.Textarea(attrs={
                'class': 'mat-form-textarea',
                'rows': 4,
                'placeholder': 'Brief description of this resource…',
            }),
            'subject': forms.Select(attrs={'class': 'mat-form-select'}),
            'file': forms.ClearableFileInput(attrs={'class': 'mat-form-file'}),
        }

    def clean_file(self):
        uploaded = self.cleaned_data.get('file')
        # On edit the file field may be unchanged (no new file selected)
        if not uploaded or not hasattr(uploaded, 'name'):
            return uploaded
        ext = os.path.splitext(uploaded.name.lower())[1]
        if ext not in ALLOWED_EXTENSIONS:
            raise forms.ValidationError(
                f"'{uploaded.name}' is not allowed. "
                f"Accepted formats: {ALLOWED_DESCRIPTION}."
            )
        return uploaded
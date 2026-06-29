import os
from django.db import models
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.contrib.auth import get_user_model

User = get_user_model()

# Protected storage for academic materials
protected_storage = FileSystemStorage(location=settings.PROTECTED_MEDIA_ROOT)

def material_upload_path(instance, filename):
    # Store under protected_media/academic_materials/
    return os.path.join("academic_materials", filename)

class AcademicMaterial(models.Model):
    SUBJECT_CHOICES = [
        ('Math', 'Mathematics'), ('Eng', 'English Language'),
        ('Phy', 'Physics'), ('Chem', 'Chemistry'), ('Bio', 'Biology'),
        ('Agri', 'Agricultural Science'), ('Comp', 'Computer Science'),
        ('TD', 'Technical Drawing'), ('Health', 'Health Science'),
        ('Lit', 'Literature in English'), ('Govt', 'Government'), ('Hist', 'History'),
        ('CRS', 'Christian Religious Studies'), ('Civic', 'Civic Education'), ('Lang', 'Languages'),
        ('Econs', 'Economics'), ('Comm', 'Commerce'), ('Acct', 'Financial Accounting'),
        ('Bus', 'Business Studies'), ('Office', 'Office Practice'), ('Mkt', 'Marketing'),
        ('General', 'General Studies'),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    subject = models.CharField(max_length=50, choices=SUBJECT_CHOICES)
    file = models.FileField(
        upload_to=material_upload_path,
        storage=protected_storage   # ✅ always stored in protected_media
    )
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    download_count = models.PositiveIntegerField(default=0)

    def supports_preview(self):
        """Check if the file type is previewable in the browser."""
        preview_extensions = ['.pdf', '.jpg', '.jpeg', '.png', '.gif', '.svg', '.webp']
        ext = os.path.splitext(self.file.name)[1].lower()
        return ext in preview_extensions

    def __str__(self):
        return self.title


class MaterialAccess(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    material = models.ForeignKey(AcademicMaterial, on_delete=models.CASCADE)
    accessed_at = models.DateTimeField(auto_now_add=True)
    last_downloaded = models.DateTimeField(null=True, blank=True)
    last_previewed = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('user', 'material')

    def __str__(self):
        return f"{self.user.username} accessed {self.material.title}"

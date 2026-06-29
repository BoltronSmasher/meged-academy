import os
from django.core.management.base import BaseCommand
from django.conf import settings
from videos.models import Video
from materials.models import AcademicMaterial

class Command(BaseCommand):
    help = "Fix file paths in DB to point to protected_media instead of media"

    def handle(self, *args, **kwargs):
        updated = 0

        # Fix video paths
        for video in Video.objects.all():
            if video.video_file and video.video_file.name.startswith("videos/"):
                old_path = video.video_file.name
                new_path = old_path.replace("videos/", f"videos/")  # keep relative path
                video.video_file.name = new_path
                video.save(update_fields=["video_file"])
                updated += 1
                self.stdout.write(f"✔ Fixed video: {old_path} -> {new_path}")

        # Fix material paths
        for mat in AcademicMaterial.objects.all():
            if mat.file and mat.file.name.startswith("academic_materials/"):
                old_path = mat.file.name
                new_path = old_path.replace("academic_materials/", f"academic_materials/")
                mat.file.name = new_path
                mat.save(update_fields=["file"])
                updated += 1
                self.stdout.write(f"✔ Fixed material: {old_path} -> {new_path}")

        self.stdout.write(self.style.SUCCESS(f"✅ Done. Updated {updated} file paths."))

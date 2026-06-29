import os
import shutil
from django.core.management.base import BaseCommand
from django.conf import settings
from videos.models import Video
from materials.models import AcademicMaterial


class Command(BaseCommand):
    help = "Move video and academic material files to protected_media and clean orphan files"

    def handle(self, *args, **options):
        protected_root = settings.PROTECTED_MEDIA_ROOT
        os.makedirs(protected_root, exist_ok=True)

        moved, skipped, deleted = 0, 0, 0

        # === Handle Videos ===
        self.stdout.write("📂 Processing videos...")
        for video in Video.objects.all():
            src = video.video_file.path
            dst = os.path.join(protected_root, "videos", os.path.basename(src))
            os.makedirs(os.path.dirname(dst), exist_ok=True)

            if os.path.exists(src) and src != dst:
                shutil.move(src, dst)
                video.video_file.name = os.path.relpath(dst, protected_root)
                video.save(update_fields=["video_file"])
                moved += 1
            else:
                skipped += 1

        # === Handle Academic Materials ===
        self.stdout.write("📂 Processing academic materials...")
        for material in AcademicMaterial.objects.all():
            src = material.file.path
            dst = os.path.join(protected_root, "academic_materials", os.path.basename(src))
            os.makedirs(os.path.dirname(dst), exist_ok=True)

            if os.path.exists(src) and src != dst:
                shutil.move(src, dst)
                material.file.name = os.path.relpath(dst, protected_root)
                material.save(update_fields=["file"])
                moved += 1
            else:
                skipped += 1

        # === Clean Orphans ===
        self.stdout.write("🧹 Cleaning orphan files...")
        valid_paths = set()

        # Collect all files referenced in DB
        for v in Video.objects.all():
            if v.video_file:
                valid_paths.add(os.path.join(protected_root, v.video_file.name))
        for m in AcademicMaterial.objects.all():
            if m.file:
                valid_paths.add(os.path.join(protected_root, m.file.name))

        # Walk through protected_media and delete orphans
        for root, dirs, files in os.walk(protected_root):
            for fname in files:
                fpath = os.path.join(root, fname)
                if fpath not in valid_paths:
                    os.remove(fpath)
                    deleted += 1

        self.stdout.write(self.style.SUCCESS(
            f"✅ Done. Moved {moved} files, Skipped {skipped}, Deleted {deleted} orphans."
        ))

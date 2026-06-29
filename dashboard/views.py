from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone
from datetime import timedelta
from announcements.models import Announcement
from attendance.models import Attendance
from quiz.models import QuizAttempt
from videos.models import Video, VideoView
from materials.models import AcademicMaterial, MaterialAccess
from questions.models import Question, Answer

@login_required
def student_dashboard(request):
    user = request.user

    latest_announcements = Announcement.objects.order_by('-created_at')[:2]
    total_attendance = Attendance.objects.filter(user=user).count()

    attempts = QuizAttempt.objects.filter(user=user)
    total_attempts = attempts.count()
    average_score = round(sum(a.score for a in attempts) / total_attempts, 2) if total_attempts else 0

    latest_videos = Video.objects.order_by('-uploaded_at')[:2]
    latest_materials = AcademicMaterial.objects.order_by('-uploaded_at')[:2]

    total_videos = Video.objects.count()
    watched_videos = VideoView.objects.filter(user=user).count()

    total_materials = AcademicMaterial.objects.count()
    accessed_materials = MaterialAccess.objects.filter(user=user).count()

    return render(request, 'dashboard/student_dashboard.html', {
        'latest_announcements': latest_announcements,
        'total_attendance': total_attendance,
        'total_attempts': total_attempts,
        'average_score': average_score,
        'latest_videos': latest_videos,
        'latest_materials': latest_materials,
        'watched_videos': watched_videos,
        'total_videos': total_videos,
        'accessed_materials': accessed_materials,
        'total_materials': total_materials,
    })

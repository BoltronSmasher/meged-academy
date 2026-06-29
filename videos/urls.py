# videos/urls.py

from django.urls import path
from . import views

urlpatterns = [
    path('',                   views.video_list,            name='video_list'),
    path('<int:pk>/stream/',   views.stream_video,          name='stream_video'),
    path('mark-watched/',      views.mark_video_watched,    name='mark_video_watched'),
    path('<int:pk>/',          views.video_detail,          name='video_detail'),
    path('update-progress/',   views.update_video_progress, name='update_video_progress'),
]

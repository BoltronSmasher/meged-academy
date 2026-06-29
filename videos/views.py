# videos/views.py
#
# WHAT: Five views — list (grouped by subject + per-student watch
#       status), streaming, the detail/player page, and two small
#       JSON endpoints the player calls to save watch progress.

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse, HttpResponseForbidden, Http404, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Q
from django.core.paginator import Paginator
from django.utils import timezone
from datetime import timedelta, datetime

from .models import Video, VideoView
from attendance.models import Attendance
import os
import json


@login_required
def video_list(request):
    subject_filter       = request.GET.get('subject', 'all')
    search_query         = request.GET.get('search', '').strip()
    sort_order            = request.GET.get('sort', 'newest')
    selected_instructor   = request.GET.get('instructor', '').strip()
    date_filter           = request.GET.get('date_filter', '')
    date_from              = request.GET.get('date_from', '').strip()
    date_to                = request.GET.get('date_to', '').strip()

    all_videos = Video.objects.all()

    if search_query:
        all_videos = all_videos.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query)
        )

    if selected_instructor:
        all_videos = all_videos.filter(
            Q(uploaded_by__username__icontains=selected_instructor) |
            Q(uploaded_by__first_name__icontains=selected_instructor) |
            Q(uploaded_by__last_name__icontains=selected_instructor)
        )

    now = timezone.now()
    if date_filter == '7_days':
        all_videos = all_videos.filter(uploaded_at__gte=now - timedelta(days=7))
    elif date_filter == '30_days':
        all_videos = all_videos.filter(uploaded_at__gte=now - timedelta(days=30))
    elif date_filter == 'custom':
        if date_from:
            try:
                all_videos = all_videos.filter(
                    uploaded_at__date__gte=datetime.strptime(date_from, '%Y-%m-%d').date()
                )
            except ValueError:
                pass
        if date_to:
            try:
                all_videos = all_videos.filter(
                    uploaded_at__date__lte=datetime.strptime(date_to, '%Y-%m-%d').date()
                )
            except ValueError:
                pass

    all_videos = all_videos.order_by('uploaded_at' if sort_order == 'oldest' else '-uploaded_at')

    subjects_choices = Video.SUBJECT_CHOICES

    # WHAT: Decides which subject groups are even worth rendering.
    # WHY:  With "all" selected, only subjects that actually have a
    #       matching video are shown — an empty accordion section
    #       for every subject with zero results would just be
    #       clutter once search/date filters are narrow.
    if subject_filter == 'all':
        available = set(all_videos.values_list('subject', flat=True))
        subjects_to_show = [c for c, _ in subjects_choices if c in available]
    else:
        subjects_to_show = [subject_filter] if subject_filter in dict(subjects_choices) else []

    all_user_views    = VideoView.objects.filter(user=request.user)
    watched_count     = all_user_views.filter(fully_watched=True).count()
    in_progress_count = all_user_views.filter(fully_watched=False, progress__gt=0).count()
    total_videos      = Video.objects.count()

    grouped_data = {}
    for code, display_name in subjects_choices:
        if code not in subjects_to_show:
            continue

        vids_for_subject = all_videos.filter(subject=code)
        page_param        = f'page_{code}'
        paginator         = Paginator(vids_for_subject, 6)
        page_obj          = paginator.get_page(request.GET.get(page_param, 1))

        # WHAT: Fetches every VideoView this student has for the
        #       current page's videos in a single query, keyed by
        #       video id.
        # WHY:  Avoids one VideoView lookup per card — the loop
        #       below just does a dict lookup instead of a query
        #       for each of the (up to 6) videos on the page.
        view_map = {
            v.video_id: v for v in
            VideoView.objects.filter(user=request.user, video__in=page_obj.object_list)
        }

        for video in page_obj:
            vv = view_map.get(video.id)
            if vv and vv.fully_watched:
                video.watch_status = 'watched'
                video.progress     = 100
            elif vv and vv.progress > 0:
                video.watch_status = 'progress'
                video.progress     = round(vv.progress)
            else:
                video.watch_status = 'unwatched'
                video.progress     = 0

        grouped_data[code] = {
            'display':    display_name,
            'page_obj':   page_obj,
            'page_param': page_param,
        }

    return render(request, 'videos/video_list.html', {
        'grouped_data':         grouped_data,
        'subjects_choices':     subjects_choices,
        'selected_subject':     subject_filter,
        'selected_instructor':  selected_instructor,
        'search_query':         search_query,
        'sort_order':           sort_order,
        'date_filter':          date_filter,
        'date_from':            date_from,
        'date_to':              date_to,
        'total_videos':         total_videos,
        'watched_count':        watched_count,
        'in_progress_count':    in_progress_count,
    })


@login_required
def stream_video(request, pk):
    """
    Serves the video file with HTTP Range support, so the browser's
    native <video> seek bar can jump to any point without
    downloading the whole file first.
    """
    video = get_object_or_404(Video, pk=pk)

    if getattr(request.user, 'role', None) not in ['student', 'admin']:
        return HttpResponseForbidden('Access denied')

    file_path = video.video_file.path
    if not os.path.exists(file_path):
        raise Http404('Video not found')

    file_size    = os.path.getsize(file_path)
    range_header = request.headers.get('Range')

    if range_header:
        # NOTE: assumes a single "bytes=start-end" range and that
        #       both ends are well-formed — browsers requesting
        #       video seeks send exactly this shape in practice, but
        #       a hand-crafted Range header (e.g. multiple ranges,
        #       or "bytes=-500" for "last 500 bytes") would raise
        #       here rather than degrade gracefully.
        start, end = range_header.replace('bytes=', '').split('-')
        start  = int(start)
        end    = int(end) if end else file_size - 1
        length = end - start + 1

        with open(file_path, 'rb') as f:
            f.seek(start)
            data = f.read(length)

        response = HttpResponse(data, status=206, content_type='video/mp4')
        response['Content-Range']  = f'bytes {start}-{end}/{file_size}'
        response['Content-Length'] = str(length)
    else:
        response = HttpResponse(open(file_path, 'rb'), content_type='video/mp4')
        response['Content-Length'] = str(file_size)

    response['Accept-Ranges'] = 'bytes'

    # Records that this student opened the stream at all — separate
    # from VideoView.progress, which only gets meaningfully updated
    # by update_video_progress as playback actually happens.
    VideoView.objects.get_or_create(user=request.user, video=video)
    return response


@login_required
def video_detail(request, pk):
    video      = get_object_or_404(Video, pk=pk)
    watch_view = None

    if getattr(request.user, 'role', None) == 'student':
        watch_view, _ = VideoView.objects.get_or_create(user=request.user, video=video)

    return render(request, 'videos/video_detail.html', {
        'video':      video,
        'watch_view': watch_view,
    })


# NOTE: csrf_exempt here, but scripts.js still reads the CSRF token
# out of megedConfig and sends it as an X-CSRFToken header on every
# call to this endpoint anyway. The exemption makes that header a
# no-op for this view specifically — harmless, just redundant. If
# csrf_exempt is ever removed, the existing JS already sends what's
# needed and nothing else has to change.
@csrf_exempt
@login_required
def mark_video_watched(request):
    if request.method == 'POST':
        data     = json.loads(request.body)
        video_id = data.get('video_id')
        try:
            video    = Video.objects.get(id=video_id)
            obj, _   = VideoView.objects.get_or_create(user=request.user, video=video)
            obj.fully_watched = True
            obj.progress      = 100
            obj.save()
        except Video.DoesNotExist:
            return JsonResponse({'error': 'Video not found'}, status=404)

        # Watching a video to completion counts toward today's
        # attendance, same trigger condition used in
        # update_video_progress below (≥50% there, 100% here).
        today = timezone.now().date()
        Attendance.objects.get_or_create(user=request.user, date=today)
        return JsonResponse({'status': 'ok'})

    return JsonResponse({'error': 'Invalid request'}, status=400)


@csrf_exempt
@login_required
def update_video_progress(request):
    """Called by scripts.js every ~5s during playback, and once on pause."""
    if request.method == 'POST':
        data          = json.loads(request.body)
        video_id      = data.get('video_id')
        progress      = float(data.get('progress', 0))
        fully_watched = data.get('fully_watched', False)

        try:
            video = Video.objects.get(id=video_id)
        except Video.DoesNotExist:
            return JsonResponse({'error': 'Video not found'}, status=404)

        vv, _       = VideoView.objects.get_or_create(user=request.user, video=video)
        # max() rather than overwrite — guards against an out-of-order
        # request (e.g. the student skipped back) reporting a lower
        # progress than what's already been saved.
        vv.progress = max(vv.progress, progress)
        if fully_watched or vv.progress >= 95:
            vv.fully_watched = True
            vv.progress      = 100
        vv.save()

        # Attendance is marked once the student is meaningfully into
        # the video (50%+), not just for opening it — see
        # stream_video, which only records that the stream started.
        if vv.progress >= 50:
            today = timezone.now().date()
            Attendance.objects.get_or_create(user=request.user, date=today)

        return JsonResponse({'status': 'ok', 'progress': vv.progress})

    return JsonResponse({'error': 'Invalid request'}, status=400)

# adminvideos/views.py
#
# WHAT: View functions for every admin video management page — a filtered,
#       subject-grouped list with per-subject pagination, upload, edit,
#       delete, bulk operations, and HTTP-range video streaming.
# HOW:  All views are protected by @user_passes_test(is_admin).
#       Standard lookups use get_object_or_404 so missing IDs return a
#       clean 404 instead of an unhandled exception.
# NOTE: stream_video_admin reads directly from the file system using
#       os.path — it does not use Django's FileResponse helper — so that
#       it can honour HTTP Range requests and support video seeking in
#       the browser without sending the entire file.

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.core.paginator import Paginator
from django.db.models import Q
from django.db.models.functions import Lower
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import datetime, timedelta
from videos.models import Video
from .forms import AdminVideoForm
from django.http import HttpResponse, Http404
import os

User = get_user_model()


# ─────────────────────────────────────────────────────────────
# is_admin  (access guard)
#
# WHAT: Predicate used by every @user_passes_test decorator in this
#       file — returns True only for authenticated staff users.
# WHY:  Centralising the check here means changing "what makes an
#       admin" (e.g. switching from is_staff to a custom permission)
#       only requires editing this one function rather than every view.
# NOTE: user.is_authenticated is evaluated first to guard against the
#       anonymous user object, which does not have is_staff.
# ─────────────────────────────────────────────────────────────
def is_admin(user):
    return user.is_authenticated and user.is_staff


# ─────────────────────────────────────────────────────────────
# video_list_admin
#
# WHAT: The main admin video management page — a filtered, sorted,
#       subject-grouped list with independent per-subject pagination.
# HOW:  Reads every filter value from the URL, narrows the queryset
#       step by step, then groups the result by subject. Each subject
#       group gets its own Paginator keyed by a unique URL parameter
#       (e.g. ?page_math=2) so paging one subject does not reset the
#       others.
# WHY:  Per-subject pagination (rather than a single global paginator)
#       avoids mixing subjects on one page and lets the admin browse
#       within a subject independently. URL-based filters keep every
#       filtered view bookmarkable and shareable.
# NOTE: The instructor dropdown is populated only from users who have
#       uploaded at least one video (video__isnull=False), so it stays
#       relevant and doesn't grow with every staff account.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def video_list_admin(request):
    # ── Read filter / sort values from the URL ──
    search_query      = request.GET.get('search', '')
    subject_filter    = request.GET.get('subject', 'all')
    sort_order        = request.GET.get('sort', 'newest')
    instructor_filter = request.GET.get('instructor', '').strip()
    date_filter       = request.GET.get('date_filter', '')
    start_date        = request.GET.get('start_date', '')
    end_date          = request.GET.get('end_date', '')

    all_videos = Video.objects.all()

    # ── Search — matches title, description, or uploader username ──
    if search_query:
        all_videos = all_videos.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(uploaded_by__username__icontains=search_query)
        )

    # ── Instructor filter — uses ID for stable, case-insensitive matching ──
    if instructor_filter:
        all_videos = all_videos.filter(uploaded_by__id=instructor_filter)

    # ── Date filter ──
    # WHAT: Narrows results to videos uploaded within the chosen window.
    # HOW:  For the 'custom' option, end_date is bumped forward by one day
    #       (timedelta(days=1)) so that videos uploaded on the end date
    #       itself are included — without this, a video uploaded at 09:00
    #       on the chosen end date would be excluded by __range's
    #       exclusive upper bound.
    # WHY:  A URL can be edited by hand, so the custom date parsing is
    #       wrapped in try/except to silently skip invalid date strings
    #       rather than crashing the page.
    if date_filter == '7_days':
        all_videos = all_videos.filter(uploaded_at__gte=timezone.now() - timedelta(days=7))
    elif date_filter == '30_days':
        all_videos = all_videos.filter(uploaded_at__gte=timezone.now() - timedelta(days=30))
    elif date_filter == 'custom' and start_date:
        try:
            start = datetime.strptime(start_date, '%Y-%m-%d')
            end   = datetime.strptime(end_date, '%Y-%m-%d') + timedelta(days=1) if end_date else timezone.now() + timedelta(days=1)
            all_videos = all_videos.filter(uploaded_at__range=(start, end))
        except ValueError:
            pass

    # ── Sorting ──
    # HOW:  Lower() makes title sorting case-insensitive so "algebra" and
    #       "Algebra" sort together rather than uppercase titles always
    #       appearing before lowercase ones.
    if sort_order == 'oldest':
        all_videos = all_videos.order_by('uploaded_at')
    elif sort_order == 'title_az':
        all_videos = all_videos.order_by(Lower('title'))
    elif sort_order == 'title_za':
        all_videos = all_videos.order_by(Lower('title').desc())
    else:  # 'newest' is the default
        all_videos = all_videos.order_by('-uploaded_at')

    # ── Group by subject with per-subject pagination ──
    # WHAT: Builds grouped_data — a dict keyed by subject code, each value
    #       holding the display name, a paginated page object, and the
    #       unique URL parameter name for that subject's page number.
    # WHY:  Each subject has its own page_param (e.g. 'page_math') so that
    #       navigating page 2 of Maths doesn't reset English back to page 1.
    subjects_choices = Video.SUBJECT_CHOICES
    if subject_filter == 'all':
        available_codes  = all_videos.values_list('subject', flat=True).distinct()
        subjects_to_show = [code for code, _ in subjects_choices if code in available_codes]
    else:
        subjects_to_show = [subject_filter] if subject_filter in dict(subjects_choices) else []

    grouped_data = {}
    for code, display_name in subjects_choices:
        if code not in subjects_to_show:
            continue

        videos_for_subject = all_videos.filter(subject=code)
        page_param  = f'page_{code}'
        page_number = request.GET.get(page_param, 1)
        paginator   = Paginator(videos_for_subject, 5)  # 5 videos per subject page
        page_obj    = paginator.get_page(page_number)

        grouped_data[code] = {
            'display':    display_name,
            'page_obj':   page_obj,
            'page_param': page_param,
        }

    # ── Instructor dropdown ──
    # WHY:  Limiting to users who have uploaded at least one video keeps the
    #       dropdown short and relevant — every name in it will actually
    #       return results when selected.
    all_instructors = (
        User.objects
        .filter(video__isnull=False)
        .distinct()
        .order_by('username')
    )

    context = {
        'grouped_data':      grouped_data,
        'subjects_choices':  subjects_choices,
        'selected_subject':  subject_filter,
        'search_query':      search_query,
        'sort_order':        sort_order,
        'all_instructors':   all_instructors,
        'instructor_filter': instructor_filter,
        'date_filter':       date_filter,
        'start_date':        start_date,
        'end_date':          end_date,
    }
    return render(request, 'adminvideos/video_list_admin.html', context)


# ─────────────────────────────────────────────────────────────
# upload_video_admin
#
# WHAT: Handles the "Upload Video" form — both the blank GET render
#       and the POST submission that saves a new video.
# HOW:  request.FILES must be passed to the form alongside request.POST
#       because the video file is a binary upload; omitting it would
#       cause the file field to always appear empty and validation to fail.
#       uploaded_by is set to request.user after the form validates, not
#       as a form field, so it cannot be forged via form submission.
# WHY:  Setting uploaded_by in the view (rather than in the form) means
#       the form stays reusable and an admin cannot accidentally or
#       deliberately attribute a video to someone else.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def upload_video_admin(request):
    if request.method == 'POST':
        form = AdminVideoForm(request.POST, request.FILES)
        if form.is_valid():
            video             = form.save(commit=False)
            video.uploaded_by = request.user
            video.save()
            messages.success(request, "Video uploaded successfully.")
            return redirect('adminvideos:video_list_admin')
        else:
            messages.error(request, "There was a problem uploading the video.")
    else:
        form = AdminVideoForm()

    return render(request, 'adminvideos/upload_video_admin.html', {'form': form})


# ─────────────────────────────────────────────────────────────
# edit_video_admin
#
# WHAT: Updates the metadata (title, description, subject) and
#       optionally replaces the video file for an existing video.
# HOW:  On GET, the form is pre-populated via instance=video.
#       On POST, the form is bound with both request.POST and
#       request.FILES so a new file can be submitted alongside
#       text field edits. Passing instance=video on POST tells
#       Django to UPDATE the existing row rather than INSERT a new one.
# WHY:  If request.FILES were omitted on the POST bind, Django would
#       treat the file field as empty and potentially clear the
#       existing video_file from the database on save.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def edit_video_admin(request, pk):
    video = get_object_or_404(Video, pk=pk)
    if request.method == 'POST':
        form = AdminVideoForm(request.POST, request.FILES, instance=video)
        if form.is_valid():
            form.save()
            messages.success(request, "Video updated successfully.")
            return redirect('adminvideos:video_list_admin')
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = AdminVideoForm(instance=video)

    return render(request, 'adminvideos/edit_video_admin.html', {
        'form': form, 'video': video
    })


# ─────────────────────────────────────────────────────────────
# delete_video_admin
#
# WHAT: Two-step delete for a single video — GET shows a confirmation
#       page, POST performs the actual deletion and redirects back to
#       the list.
# WHY:  Requiring a POST prevents accidental deletion if the URL is
#       prefetched by a browser, crawled by a bot, or visited by
#       clicking the wrong link.
# NOTE: Deleting the Video object also removes the file from storage
#       if the model's delete() method or a post_delete signal handles
#       file cleanup. If no such handler exists, the file will remain
#       on disk after the DB row is removed.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def delete_video_admin(request, pk):
    video = get_object_or_404(Video, pk=pk)
    if request.method == 'POST':
        video.delete()
        messages.success(request, "Video deleted successfully.")
        return redirect('adminvideos:video_list_admin')
    return render(request, 'adminvideos/confirm_delete_video.html', {'video': video})


# ─────────────────────────────────────────────────────────────
# bulk_action
#
# WHAT: Processes a bulk operation (delete or subject reassignment)
#       on a set of admin-selected videos in a single request.
# HOW:  The list page's bulk form POSTs a list of video IDs
#       (selected_videos) and an action string. This view dispatches
#       to the correct queryset operation based on the action:
#         'delete'            — deletes all selected videos
#         'reassign_<code>'   — updates all selected videos' subject field
# WHY:  Operating on a queryset (.filter(id__in=selected_ids)) applies
#       the change in a single SQL statement regardless of how many
#       videos are selected, which is far more efficient than looping
#       over each video individually.
# NOTE: @require_POST ensures this view can only be reached via a form
#       submission, not by visiting the URL directly in a browser.
#       This prevents accidental or malicious GET-triggered bulk deletes.
# ─────────────────────────────────────────────────────────────
from django.views.decorators.http import require_POST

@require_POST
@user_passes_test(is_admin)
def bulk_action(request):
    action       = request.POST.get('action')
    selected_ids = request.POST.getlist('selected_videos')

    if not selected_ids:
        messages.warning(request, "No videos selected.")
        return redirect('adminvideos:video_list_admin')

    if action == "delete":
        Video.objects.filter(id__in=selected_ids).delete()
        messages.success(request, f"{len(selected_ids)} video(s) deleted.")

    elif action and action.startswith("reassign_"):
        # WHAT: Extracts the target subject code from the action string
        #       (e.g. 'reassign_math' → 'math') and validates it against
        #       the model's SUBJECT_CHOICES before updating.
        # WHY:  Validating new_subject prevents an attacker from POSTing
        #       an arbitrary string as a subject code, which could corrupt
        #       the subject field for many videos at once.
        new_subject = action.split("reassign_")[1]
        if new_subject in dict(Video.SUBJECT_CHOICES):
            Video.objects.filter(id__in=selected_ids).update(subject=new_subject)
            messages.success(request, f"{len(selected_ids)} video(s) reassigned to {dict(Video.SUBJECT_CHOICES)[new_subject]}.")
        else:
            messages.error(request, "Invalid subject selected for reassignment.")
    else:
        messages.warning(request, "Invalid bulk action.")

    return redirect('adminvideos:video_list_admin')


# ─────────────────────────────────────────────────────────────
# stream_video_admin
#
# WHAT: Serves the raw video file to the browser, with support for
#       HTTP Range requests so that the <video> element can seek to
#       any point without downloading the entire file first.
# HOW:  Reads the 'Range' request header (e.g. "bytes=0-1048575").
#       If present, it responds with HTTP 206 Partial Content and
#       only the requested byte range. If absent, it sends the whole
#       file with HTTP 200.
#       'Accept-Ranges: bytes' is always included so the browser
#       knows it can make range requests.
# WHY:  Without range support, clicking anywhere on the video scrubber
#       would force the browser to restart the download from byte 0,
#       making seeking unusable on large files. HTTP 206 is the
#       standard mechanism for resumable / seek-able media streaming.
# NOTE: os.path.exists() is checked before opening the file because
#       the database row and the file on disk can become out of sync
#       (e.g. if a file is manually deleted from storage). Raising Http404
#       gives a clean error rather than an unhandled OSError.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def stream_video_admin(request, pk):
    video = get_object_or_404(Video, pk=pk)

    file_path = video.video_file.path
    if not os.path.exists(file_path):
        raise Http404("Video not found")

    file_size    = os.path.getsize(file_path)
    range_header = request.headers.get('Range')

    if range_header:
        # Parse "bytes=<start>-<end>" — end may be absent (means "to EOF")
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
        # No Range header — send the full file
        response = HttpResponse(open(file_path, 'rb'), content_type='video/mp4')
        response['Content-Length'] = str(file_size)

    response['Accept-Ranges'] = 'bytes'
    return response

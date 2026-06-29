# materials/views.py

import mimetypes
import os
from datetime import timedelta, datetime

from django.shortcuts import render, redirect, get_object_or_404
from django.http import FileResponse, Http404
from django.db.models import Q
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.core.paginator import Paginator

from .models import AcademicMaterial, MaterialAccess

PER_SUBJECT = 5   # materials per subject page


@login_required
def material_list(request):
    search              = request.GET.get('search', '').strip()
    selected_subject    = request.GET.get('subject', '')
    selected_instructor = request.GET.get('instructor', '').strip()
    sort                = request.GET.get('sort', 'newest')
    date_filter         = request.GET.get('date_filter', '')
    date_from           = request.GET.get('date_from', '').strip()
    date_to             = request.GET.get('date_to', '').strip()

    materials = AcademicMaterial.objects.all()

    if search:
        materials = materials.filter(
            Q(title__icontains=search) | Q(description__icontains=search)
        )

    if selected_subject and selected_subject != 'all':
        materials = materials.filter(subject=selected_subject)

    if selected_instructor:
        materials = materials.filter(
            Q(uploaded_by__username__icontains=selected_instructor) |
            Q(uploaded_by__first_name__icontains=selected_instructor) |
            Q(uploaded_by__last_name__icontains=selected_instructor)
        )

    now = timezone.now()
    if date_filter == '7_days':
        materials = materials.filter(uploaded_at__gte=now - timedelta(days=7))
    elif date_filter == '30_days':
        materials = materials.filter(uploaded_at__gte=now - timedelta(days=30))
    elif date_filter == 'custom':
        if date_from:
            try:
                materials = materials.filter(
                    uploaded_at__date__gte=datetime.strptime(date_from, '%Y-%m-%d').date()
                )
            except ValueError:
                pass
        if date_to:
            try:
                materials = materials.filter(
                    uploaded_at__date__lte=datetime.strptime(date_to, '%Y-%m-%d').date()
                )
            except ValueError:
                pass

    if sort == 'oldest':
        materials = materials.order_by('uploaded_at')
    elif sort == 'popular':
        materials = materials.order_by('-download_count')
    else:
        materials = materials.order_by('-uploaded_at')

    # ── Group by subject with per-subject pagination ──
    grouped_materials = {}
    base_q = request.GET.copy()

    for code, label in AcademicMaterial.SUBJECT_CHOICES:
        group_qs   = materials.filter(subject=code)
        if not group_qs.exists():
            continue

        page_param = f'mat_page_{code}'
        page_obj   = Paginator(group_qs, PER_SUBJECT).get_page(request.GET.get(page_param, 1))

        q = base_q.copy()
        q.pop(page_param, None)

        grouped_materials[label] = {
            'items':      page_obj,       # page_obj replaces raw queryset
            'count':      group_qs.count(),
            'page_obj':   page_obj,
            'page_param': page_param,
            'qs_prefix':  q.urlencode(),
        }

    # ── Stats ──
    total_count     = AcademicMaterial.objects.count()
    total_subjects  = AcademicMaterial.objects.values('subject').distinct().count()
    my_downloads    = MaterialAccess.objects.filter(
        user=request.user, last_downloaded__isnull=False
    ).count()

    return render(request, 'materials/material_list.html', {
        'grouped_materials':    grouped_materials,
        'subjects':             AcademicMaterial.SUBJECT_CHOICES,
        'selected_subject':     selected_subject,
        'selected_instructor':  selected_instructor,
        'search_query':         search,
        'sort_order':           sort,
        'date_filter':          date_filter,
        'date_from':            date_from,
        'date_to':              date_to,
        'total_count':          total_count,
        'total_subjects':       total_subjects,
        'my_downloads':         my_downloads,
    })


@login_required
def download_material(request, pk):
    material = get_object_or_404(AcademicMaterial, pk=pk)
    material.download_count += 1
    material.save(update_fields=['download_count'])

    MaterialAccess.objects.update_or_create(
        user=request.user, material=material,
        defaults={'last_downloaded': timezone.now()}
    )

    return FileResponse(
        material.file.open('rb'),
        as_attachment=True,
        filename=material.file.name
    )


@login_required
def preview_material(request, pk):
    material = get_object_or_404(AcademicMaterial, pk=pk)

    if not material.supports_preview():
        messages.error(request, 'This file cannot be previewed.')
        return redirect('material_list')

    access, _ = MaterialAccess.objects.get_or_create(user=request.user, material=material)
    access.last_previewed = timezone.now()
    access.save()

    content_types = {
        '.pdf': 'application/pdf', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
        '.png': 'image/png', '.gif': 'image/gif',
        '.svg': 'image/svg+xml', '.webp': 'image/webp',
    }
    file_ext  = os.path.splitext(material.file.name.lower())[1]
    response  = FileResponse(material.file.open('rb'))
    response['Content-Type']        = content_types.get(file_ext, 'application/octet-stream')
    response['Content-Disposition'] = f'inline; filename="{material.file.name}"'
    return response
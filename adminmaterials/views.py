# adminmaterials/views.py
#
# WHAT: Six admin-only views covering the full materials management
#       workflow — list (with filters, grouping, and bulk delete),
#       upload, edit, delete, and inline preview.

import os
import mimetypes
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.http import FileResponse, Http404
from django.contrib.auth.decorators import user_passes_test
from django.core.paginator import Paginator
from django.db.models import Q
from materials.models import AcademicMaterial
from .forms import AdminMaterialForm
from notifications.utils import notify_all_students
from django.contrib.auth import get_user_model

User = get_user_model()


def is_admin(user):
    # WHAT: The permission test used by every @user_passes_test
    #       decorator in this file.
    # WHY:  user_passes_test(is_admin) is used throughout this app
    #       instead of @login_required + @staff_member_required,
    #       because it lets the permission check be defined once in
    #       one place — if the rule ever changes (e.g. a specific
    #       admin role rather than is_staff), only this function
    #       needs updating.
    return user.is_authenticated and user.is_staff


# WHAT: Maps short filter keys to the actual file extensions they
#       cover, plus a display label shown in the File Type dropdown.
# HOW:  Used in two places: in views.py to filter materials
#       by extension in Python (after the queryset is retrieved),
#       and to build the doc_type_choices list passed to the template.
DOC_TYPE_MAP = {
    'pdf':   (['.pdf'],               'PDF'),
    'word':  (['.doc', '.docx'],      'Word'),
    'excel': (['.xls', '.xlsx'],      'Excel'),
    'ppt':   (['.ppt', '.pptx'],      'PowerPoint'),
    'other': (['.odt', '.ods', '.odp'], 'LibreOffice'),
}


def _detect_doc_type(filename):
    # WHAT: Returns a (key, label) pair for a file's extension —
    #       e.g. "report.pdf" → ('pdf', 'PDF').
    # HOW:  Leading underscore marks this as a private helper used
    #       only inside this file, not exposed as a URL or called
    #       from other apps.
    # WHY:  Called once per material in material_list_admin so the
    #       template can render the coloured file-type badge
    #       (mat-type-pdf, mat-type-word, etc.) without repeating
    #       this logic in the template itself.
    ext = os.path.splitext(filename.lower())[1]
    for key, (exts, label) in DOC_TYPE_MAP.items():
        if ext in exts:
            return key, label
    return 'other', 'Document'


# ─────────────────────────────────────────────────────────────
# material_list_admin
#
# WHAT: The main admin materials page — filters, groups by subject
#       with per-subject pagination, and wires up the bulk-delete
#       form and the file-type badges.
# HOW:  Broadly the same pattern as material_list in the student-
#       facing materials/views.py (search/filter → sort → group
#       by subject → paginate per subject), but with extra admin-
#       only filters (instructor dropdown, doc_type, more sort
#       options) and the bulk-delete checkbox form wrapping the list.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def material_list_admin(request):
    search_query        = request.GET.get('search', '').strip()
    subject_filter      = request.GET.get('subject', 'all')
    instructor_filter   = request.GET.get('instructor', '').strip()
    sort_order          = request.GET.get('sort', 'newest')
    doc_type_filter     = request.GET.get('doc_type', '')

    materials = AcademicMaterial.objects.select_related('uploaded_by').all()

    if search_query:
        materials = materials.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query)
        )

    # WHY: Instructor filter uses the user's ID (from the dropdown)
    #       rather than a username text search, so it matches
    #       exactly one specific instructor rather than anyone whose
    #       name partially matches a typed string.
    if instructor_filter:
        materials = materials.filter(uploaded_by__id=instructor_filter)

    sort_map = {
        'newest':    '-uploaded_at',
        'oldest':    'uploaded_at',
        'popular':   '-download_count',
        'title_az':  'title',
        'title_za':  '-title',
    }
    materials = materials.order_by(sort_map.get(sort_order, '-uploaded_at'))

    # WHAT: Doc-type filtering is done in Python AFTER the queryset
    #       is fetched from the database (converted to a list), not
    #       as a database WHERE clause.
    # WHY:  The file extension isn't stored as its own database
    #       column — it's part of the file's name string —  so
    #       Django can't filter by it at the database level without
    #       a raw SQL LIKE clause. Filtering in Python after the
    #       fetch is simpler and avoids the complication of
    #       constructing a raw query.
    if doc_type_filter and doc_type_filter in DOC_TYPE_MAP:
        allowed_exts = set(DOC_TYPE_MAP[doc_type_filter][0])
        materials = [
            m for m in materials
            if os.path.splitext(m.file.name.lower())[1] in allowed_exts
        ]
    else:
        materials = list(materials)

    # Annotate each material object with its type key and label
    # so the template can render the coloured badge without calling
    # _detect_doc_type itself.
    for m in materials:
        m.doc_type_key, m.doc_type_label = _detect_doc_type(m.file.name)

    # ── Subject grouping with per-subject pagination ──
    # WHAT: If a specific subject is selected, only that one group
    #       is shown. If "all", only subjects that actually have
    #       at least one matching material are shown (empty subjects
    #       are skipped, same as in material_list/views.py).
    subject_choices = AcademicMaterial.SUBJECT_CHOICES
    if subject_filter == 'all':
        codes_with_items = {m.subject for m in materials}
        subjects_to_show = [c for c, _ in subject_choices if c in codes_with_items]
    else:
        subjects_to_show = [subject_filter] if subject_filter in dict(subject_choices) else []

    base_q = request.GET.copy()
    grouped_data = {}
    has_any = False

    for code, display in subject_choices:
        if code not in subjects_to_show:
            continue
        group = [m for m in materials if m.subject == code]
        if group:
            has_any = True
        page_param  = f'page_{code}'
        paginator   = Paginator(group, 5)
        page_obj    = paginator.get_page(request.GET.get(page_param, 1))
        q = base_q.copy(); q.pop(page_param, None)
        grouped_data[code] = {
            'display':    display,
            'page_obj':   page_obj,
            'page_param': page_param,
            'qs_prefix':  q.urlencode(),
        }

    # WHAT: The instructor dropdown only lists users who have
    #       actually uploaded at least one material, not every user
    #       in the system — keeping the dropdown focused and short.
    all_instructors = (
        User.objects
        .filter(academicmaterial__isnull=False)
        .distinct()
        .order_by('username')
    )

    return render(request, 'adminmaterials/material_list_admin.html', {
        'grouped_data':      grouped_data,
        'has_any':           has_any,
        'subjects_choices':  subject_choices,
        'selected_subject':  subject_filter,
        'search_query':      search_query,
        'instructor_filter': instructor_filter,
        'all_instructors':   all_instructors,
        'sort_order':        sort_order,
        'doc_type_filter':   doc_type_filter,
        'doc_type_choices':  [(k, v[1]) for k, v in DOC_TYPE_MAP.items()],
    })


# ─────────────────────────────────────────────────────────────
# bulk_delete_materials
#
# WHAT: Deletes all materials whose IDs were checked in the bulk-
#       delete form on the list page.
# HOW:  request.POST.getlist('material_ids') reads all checked
#       checkbox values at once — the checkboxes use the same name
#       attribute ("material_ids") so they all submit together as
#       a list. filter(pk__in=ids).delete() deletes them all in a
#       single database statement rather than one delete per ID.
# WHY:  Only responds to POST — a GET to this URL (e.g. from a
#       prefetch or accidentally following a link) does nothing
#       except redirect back to the list, so bulk deletion can't
#       happen without the admin deliberately submitting the form.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def bulk_delete_materials(request):
    if request.method == 'POST':
        ids = request.POST.getlist('material_ids')
        if ids:
            deleted_count, _ = AcademicMaterial.objects.filter(pk__in=ids).delete()
            messages.success(request, f'{deleted_count} material(s) deleted.')
        else:
            messages.warning(request, 'No materials selected.')
    return redirect('adminmaterials:material_list_admin')


# ─────────────────────────────────────────────────────────────
# upload_material_admin
#
# WHAT: Displays and processes the "Upload Material" form.
# HOW:  commit=False lets uploaded_by be set to the current admin
#       before the database save — same pattern used in
#       ask_question (questions/views.py) and register (users/views.py).
#       After a successful upload, all students are notified via
#       notify_all_students from the notifications app.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def upload_material_admin(request):
    if request.method == 'POST':
        form = AdminMaterialForm(request.POST, request.FILES)
        if form.is_valid():
            material             = form.save(commit=False)
            material.uploaded_by = request.user
            material.save()
            notify_all_students(
                notif_type='material',
                message=f'📚 New material: "{material.title}"',
                link='/materials/',
                exclude_user=request.user,
            )
            messages.success(request, 'Material uploaded successfully.')
            return redirect('adminmaterials:material_list_admin')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = AdminMaterialForm()
    return render(request, 'adminmaterials/upload_material_admin.html', {'form': form})


# ─────────────────────────────────────────────────────────────
# edit_material_admin
#
# WHAT: Displays and processes the "Edit Material" form for one
#       existing material.
# HOW:  instance=material pre-fills the form with the existing
#       values so the admin only needs to change what they want to
#       update. request.FILES must be passed so a replacement file
#       can actually be submitted — omitting it would make the
#       file field appear but silently ignore any new file chosen.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def edit_material_admin(request, pk):
    material = get_object_or_404(AcademicMaterial, pk=pk)
    if request.method == 'POST':
        form = AdminMaterialForm(request.POST, request.FILES, instance=material)
        if form.is_valid():
            form.save()
            messages.success(request, 'Material updated successfully.')
            return redirect('adminmaterials:material_list_admin')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = AdminMaterialForm(instance=material)
    return render(request, 'adminmaterials/edit_material_admin.html', {
        'form': form, 'material': material,
    })


# ─────────────────────────────────────────────────────────────
# delete_material_admin
#
# WHAT: Confirmation page and processor for deleting one material.
# HOW:  Same GET-shows-warning / POST-actually-deletes pattern as
#       the student-side confirm_delete views in questions/views.py —
#       visiting the URL on GET only renders the confirmation page,
#       the actual .delete() only runs when the admin clicks
#       "Yes, Delete" and the form POSTs.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def delete_material_admin(request, pk):
    material = get_object_or_404(AcademicMaterial, pk=pk)
    if request.method == 'POST':
        material.delete()
        messages.success(request, 'Material deleted successfully.')
        return redirect('adminmaterials:material_list_admin')
    return render(request, 'adminmaterials/confirm_delete_material.html', {
        'material': material
    })


# ─────────────────────────────────────────────────────────────
# view_material
#
# WHAT: Serves the material file directly in the browser (inline
#       preview rather than a forced download).
# HOW:  mimetypes.guess_type() infers the correct Content-Type
#       from the file's name — e.g. 'application/pdf' for PDFs,
#       'application/vnd.openxmlformats...' for .docx — which
#       tells the browser whether it can display the file itself
#       or needs to hand it off to another app.
# NOTE: Unlike students, admins access this view directly — there
#       is no download_count increment or MaterialAccess record
#       created here, because admin views should not inflate the
#       student-facing download statistics.
# ─────────────────────────────────────────────────────────────
@user_passes_test(is_admin)
def view_material(request, pk):
    material = get_object_or_404(AcademicMaterial, pk=pk)
    mime, _  = mimetypes.guess_type(material.file.name)
    response = FileResponse(
        material.file.open('rb'),
        content_type=mime or 'application/octet-stream',
    )
    filename = os.path.basename(material.file.name)
    response['Content-Disposition'] = f'inline; filename="{filename}"'
    return response

# adminmaterials/urls.py
#
# WHAT: Maps six URLs to the six view functions in views.py.
# WHY:  app_name is REQUIRED — templates reference these with the
#       namespace prefix, e.g. {% url 'adminmaterials:material_list_admin' %}.
# NOTE: All six views are protected by @user_passes_test(is_admin)
#       in views.py — there is no need for the URLs themselves to
#       add further access control, the views already reject any
#       non-staff request before they do anything.

from django.urls import path
from . import views

app_name = 'adminmaterials'

urlpatterns = [
    path('',               views.material_list_admin,   name='material_list_admin'),
    path('upload/',        views.upload_material_admin, name='upload_material_admin'),
    path('bulk-delete/',   views.bulk_delete_materials, name='bulk_delete_materials'),
    path('<int:pk>/edit/', views.edit_material_admin,   name='edit_material_admin'),
    path('<int:pk>/delete/', views.delete_material_admin, name='delete_material_admin'),
    path('<int:pk>/view/', views.view_material,         name='view_material_admin'),
]

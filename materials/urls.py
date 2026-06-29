from django.urls import path
from . import views

urlpatterns = [
    path('', views.material_list, name='material_list'),   
    path('<int:pk>/preview/', views.preview_material, name='preview_material'),  # ✅ NEW
    path('<int:pk>/download/', views.download_material, name='download_material'),

]

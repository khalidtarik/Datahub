"""
URL Configuration for Files App
"""

from django.urls import path
from . import views

app_name = 'files'

urlpatterns = [
    path('upload/', views.upload_view, name='upload'),
    path('my-files/', views.my_files_view, name='my_files'),
    path('rename/<int:file_id>/', views.rename_file_view, name='rename_file'),
    path('replace/<int:file_id>/', views.replace_file_view, name='replace_file'),
    path('delete/<int:file_id>/', views.delete_file_view, name='delete_file'),
    path('download/<int:file_id>/', views.download_file_view, name='download_file'),
]

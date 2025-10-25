"""
Django Admin Configuration for Files App
"""

from django.contrib import admin
from .models import CSVFile


@admin.register(CSVFile)
class CSVFileAdmin(admin.ModelAdmin):
    """
    Admin interface for CSVFile model
    """
    list_display = ('file_name', 'user', 'get_file_size_display', 'is_active', 'upload_date', 'last_modified')
    list_filter = ('is_active', 'upload_date', 'user')
    search_fields = ('file_name', 'user__username', 'user__email')
    ordering = ('-upload_date',)
    readonly_fields = ('upload_date', 'last_modified', 'file_size')

    fieldsets = (
        ('File Information', {
            'fields': ('file_name', 'file_path', 'file_size')
        }),
        ('Owner', {
            'fields': ('user',)
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('Timestamps', {
            'fields': ('upload_date', 'last_modified')
        }),
    )

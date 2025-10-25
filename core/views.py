"""
Core Views for DataHub
"""

from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from files.models import CSVFile


@login_required
def home_view(request):
    """
    Home Page View

    Display:
        - Welcome message
        - User statistics (files uploaded, storage used)
        - Quick navigation links
    """
    user = request.user

    # Get user's files
    user_files = CSVFile.objects.filter(user=user, is_active=True)
    files_count = user_files.count()

    # Calculate total storage used
    total_storage = sum(file.file_size for file in user_files)
    total_storage_mb = round(total_storage / (1024 * 1024), 2)

    # Calculate storage percentage (max 75 MB for 3 files)
    max_storage_mb = 75  # 3 files * 25 MB each
    storage_percentage = min((total_storage_mb / max_storage_mb) * 100, 100)

    context = {
        'files_count': files_count,
        'max_files': 3,
        'total_storage_mb': total_storage_mb,
        'max_storage_mb': max_storage_mb,
        'storage_percentage': storage_percentage,
        'can_upload': files_count < 3,
    }

    return render(request, 'core/home.html', context)

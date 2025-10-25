"""
File Management Views for DataHub
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, FileResponse, Http404
from django.views.decorators.http import require_POST
from .models import CSVFile
import os


@login_required
def upload_view(request):
    """
    CSV File Upload View

    GET: Display upload form with drag-and-drop zone
    POST: Process file upload

    Flow:
        1. Check if user can upload (max 3 files)
        2. Validate file (CSV, max 25MB)
        3. Save file to storage
        4. Create CSVFile record
        5. Redirect to My Files page
    """
    user = request.user

    # Check if user can upload more files
    can_upload = CSVFile.can_user_upload(user)
    files_count = CSVFile.get_user_file_count(user)

    if request.method == 'POST':
        if not can_upload:
            messages.error(request, 'You have reached the maximum limit of 3 files. Please delete a file to upload a new one.')
            return redirect('files:my_files')

        # Get uploaded file
        uploaded_file = request.FILES.get('csv_file')

        if not uploaded_file:
            messages.error(request, 'No file was uploaded.')
            return render(request, 'files/upload.html', {'can_upload': can_upload, 'files_count': files_count})

        # Validate file extension
        if not uploaded_file.name.endswith('.csv'):
            messages.error(request, 'Only CSV files are allowed.')
            return render(request, 'files/upload.html', {'can_upload': can_upload, 'files_count': files_count})

        # Validate file size (25 MB)
        max_size = 25 * 1024 * 1024  # 25 MB
        if uploaded_file.size > max_size:
            messages.error(request, 'File size must not exceed 25 MB.')
            return render(request, 'files/upload.html', {'can_upload': can_upload, 'files_count': files_count})

        # Create CSVFile record
        try:
            csv_file = CSVFile.objects.create(
                user=user,
                file_name=uploaded_file.name,
                file_path=uploaded_file,
                file_size=uploaded_file.size
            )

            messages.success(request, f'File "{uploaded_file.name}" uploaded successfully!')
            return redirect('files:my_files')

        except Exception as e:
            messages.error(request, f'Error uploading file: {str(e)}')
            return render(request, 'files/upload.html', {'can_upload': can_upload, 'files_count': files_count})

    context = {
        'can_upload': can_upload,
        'files_count': files_count,
        'max_files': 3
    }

    return render(request, 'files/upload.html', context)


@login_required
def my_files_view(request):
    """
    My Files View

    Display all active files for the current user
    Show file name, size, upload date, and action buttons (rename, replace, delete)
    """
    user = request.user

    # Get all active files for user
    files = CSVFile.objects.filter(user=user, is_active=True).order_by('-upload_date')

    # Calculate total storage
    total_storage = sum(file.file_size for file in files)
    total_storage_mb = round(total_storage / (1024 * 1024), 2)

    context = {
        'files': files,
        'files_count': files.count(),
        'max_files': 3,
        'total_storage_mb': total_storage_mb,
        'max_storage_mb': 75,
        'can_upload': files.count() < 3
    }

    return render(request, 'files/my_files.html', context)


@login_required
@require_POST
def rename_file_view(request, file_id):
    """
    Rename File (AJAX endpoint)

    POST: Rename file

    Returns:
        JSON: Success status and message
    """
    user = request.user
    csv_file = get_object_or_404(CSVFile, id=file_id, user=user, is_active=True)

    new_name = request.POST.get('new_name', '').strip()

    if not new_name:
        return JsonResponse({'success': False, 'message': 'File name cannot be empty'})

    # Ensure .csv extension
    if not new_name.endswith('.csv'):
        new_name += '.csv'

    # Check if name already exists
    if CSVFile.objects.filter(user=user, file_name=new_name, is_active=True).exclude(id=file_id).exists():
        return JsonResponse({'success': False, 'message': 'A file with this name already exists'})

    # Rename file
    csv_file.file_name = new_name
    csv_file.save()

    return JsonResponse({'success': True, 'message': 'File renamed successfully', 'new_name': new_name})


@login_required
@require_POST
def replace_file_view(request, file_id):
    """
    Replace File

    POST: Replace existing file with new file

    Flow:
        1. Get existing file
        2. Validate new file
        3. Delete old file from storage
        4. Save new file
        5. Update CSVFile record
    """
    user = request.user
    csv_file = get_object_or_404(CSVFile, id=file_id, user=user, is_active=True)

    # Get new uploaded file
    uploaded_file = request.FILES.get('new_file')

    if not uploaded_file:
        messages.error(request, 'No file was uploaded.')
        return redirect('files:my_files')

    # Validate file extension
    if not uploaded_file.name.endswith('.csv'):
        messages.error(request, 'Only CSV files are allowed.')
        return redirect('files:my_files')

    # Validate file size (25 MB)
    max_size = 25 * 1024 * 1024
    if uploaded_file.size > max_size:
        messages.error(request, 'File size must not exceed 25 MB.')
        return redirect('files:my_files')

    try:
        # Delete old file from storage
        if csv_file.file_path:
            if os.path.isfile(csv_file.file_path.path):
                os.remove(csv_file.file_path.path)

        # Update file
        csv_file.file_path = uploaded_file
        csv_file.file_size = uploaded_file.size
        csv_file.save()

        messages.success(request, f'File "{csv_file.file_name}" replaced successfully!')

    except Exception as e:
        messages.error(request, f'Error replacing file: {str(e)}')

    return redirect('files:my_files')


@login_required
@require_POST
def delete_file_view(request, file_id):
    """
    Delete File (Soft Delete)

    POST: Mark file as inactive (soft delete)

    Returns:
        JSON: Success status and message
    """
    user = request.user
    csv_file = get_object_or_404(CSVFile, id=file_id, user=user, is_active=True)

    # Soft delete
    csv_file.is_active = False
    csv_file.save()

    return JsonResponse({'success': True, 'message': f'File "{csv_file.file_name}" deleted successfully'})


@login_required
def download_file_view(request, file_id):
    """
    Download File

    GET: Download CSV file
    """
    user = request.user
    csv_file = get_object_or_404(CSVFile, id=file_id, user=user, is_active=True)

    try:
        file_path = csv_file.file_path.path

        if not os.path.exists(file_path):
            raise Http404('File not found')

        response = FileResponse(open(file_path, 'rb'), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{csv_file.file_name}"'

        return response

    except Exception as e:
        messages.error(request, f'Error downloading file: {str(e)}')
        return redirect('files:my_files')

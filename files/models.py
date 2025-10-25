"""
File Management Models for DataHub

This module defines:
- CSVFile: Model for uploaded CSV files with validation
"""

from django.db import models
from django.conf import settings
from django.utils import timezone
from django.core.exceptions import ValidationError
import uuid
import os


def validate_csv_file(file):
    """
    Validate uploaded file is CSV

    Args:
        file: Uploaded file object

    Raises:
        ValidationError: If file is not CSV or exceeds size limit
    """
    # Check file extension
    ext = os.path.splitext(file.name)[1].lower()
    if ext != '.csv':
        raise ValidationError('Only CSV files are allowed')

    # Check file size (25MB max)
    max_size = 25 * 1024 * 1024  # 25 MB in bytes
    if file.size > max_size:
        raise ValidationError('File size must not exceed 25 MB')


class CSVFile(models.Model):
    """
    CSV File Model

    Fields:
        user: ForeignKey to User (file owner)
        file_name: CharField (display name, user can edit)
        file_path: FileField (actual CSV file path)
        file_size: IntegerField (file size in bytes)
        upload_date: DateTimeField (upload timestamp)
        last_modified: DateTimeField (last modification timestamp)
        is_active: BooleanField (for soft delete)
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='csv_files',
        help_text='File owner'
    )

    file_name = models.CharField(
        max_length=255,
        help_text='Display name (user can edit)'
    )

    file_path = models.FileField(
        upload_to='csv_files/',
        validators=[validate_csv_file],
        help_text='CSV file path'
    )

    file_size = models.IntegerField(
        help_text='File size in bytes'
    )

    upload_date = models.DateTimeField(
        auto_now_add=True,
        help_text='Upload timestamp'
    )

    last_modified = models.DateTimeField(
        auto_now=True,
        help_text='Last modification timestamp'
    )

    is_active = models.BooleanField(
        default=True,
        help_text='Active status (for soft delete)'
    )

    class Meta:
        verbose_name = 'CSV File'
        verbose_name_plural = 'CSV Files'
        ordering = ['-upload_date']

    def __str__(self):
        return f"{self.file_name} - {self.user.username}"

    def get_file_size_display(self):
        """
        Get human-readable file size

        Returns:
            str: File size in KB or MB
        """
        size_kb = self.file_size / 1024
        if size_kb < 1024:
            return f"{size_kb:.2f} KB"
        else:
            size_mb = size_kb / 1024
            return f"{size_mb:.2f} MB"

    def soft_delete(self):
        """
        Soft delete the file (mark as inactive)
        """
        self.is_active = False
        self.save()

    def hard_delete(self):
        """
        Hard delete - remove file from storage and database
        """
        # Delete physical file
        if self.file_path:
            if os.path.isfile(self.file_path.path):
                os.remove(self.file_path.path)

        # Delete database record
        self.delete()

    @staticmethod
    def get_user_file_count(user):
        """
        Get count of active files uploaded by user

        Args:
            user: User instance

        Returns:
            int: Number of active files
        """
        return CSVFile.objects.filter(user=user, is_active=True).count()

    @staticmethod
    def can_user_upload(user):
        """
        Check if user can upload more files (max 3)

        Args:
            user: User instance

        Returns:
            bool: True if user can upload, False otherwise
        """
        return CSVFile.get_user_file_count(user) < 3

    def get_dataframe(self):
        """
        Load CSV file as pandas DataFrame

        Returns:
            DataFrame: pandas DataFrame or None if error
        """
        try:
            import pandas as pd
            return pd.read_csv(self.file_path.path)
        except Exception as e:
            return None

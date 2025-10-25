"""
Authentication Models for DataHub

This module defines:
- User: Custom user model with username, email, lockout protection
- VerificationCode: Email verification codes (6-digit)
- LoginAttempt: Failed login attempt tracking
"""

from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.conf import settings
from datetime import timedelta
import secrets
import string


def validate_email_format(email):
    """
    Validate email format (basic validation)

    Args:
        email (str): Email address to validate

    Raises:
        ValidationError: If email format is invalid
    """
    if '@' not in email or '.' not in email.split('@')[1]:
        raise ValidationError('Please enter a valid email address')


class UserManager(BaseUserManager):
    """
    Custom User Manager for email-based authentication
    """

    def create_user(self, username, email, password=None, **extra_fields):
        """
        Create and save a regular user

        Args:
            username (str): User's username
            email (str): User's email address
            password (str): User's password
            **extra_fields: Additional fields

        Returns:
            User: Created user instance
        """
        if not username:
            raise ValueError('Username is required')
        if not email:
            raise ValueError('Email address is required')

        email = self.normalize_email(email)
        user = self.model(username=username, email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)

        return user

    def create_superuser(self, username, email, password=None, **extra_fields):
        """
        Create and save a superuser

        Args:
            username (str): Superuser's username
            email (str): Superuser's email address
            password (str): Superuser's password
            **extra_fields: Additional fields

        Returns:
            User: Created superuser instance
        """
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True')

        return self.create_user(username, email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """
    Custom User Model

    Fields:
        username: CharField (unique, primary identifier for login)
        email: EmailField (unique, for verification and notifications)
        is_testx_user: BooleanField (whether user logged in via TestX OAuth)
        failed_login_attempts: IntegerField (count of consecutive failed logins)
        account_locked_until: DateTimeField (lockout expiration time)
        is_active: BooleanField (account active status)
        is_staff: BooleanField (admin panel access)
        created_at: DateTimeField (account creation timestamp)
        updated_at: DateTimeField (last update timestamp)
    """

    username = models.CharField(
        max_length=150,
        unique=True,
        help_text='Username (unique)'
    )

    email = models.EmailField(
        unique=True,
        validators=[validate_email_format],
        help_text='Email address'
    )

    is_testx_user = models.BooleanField(
        default=False,
        help_text='Whether user logged in via TestX OAuth'
    )

    failed_login_attempts = models.IntegerField(
        default=0,
        help_text='Count of consecutive failed login attempts'
    )

    account_locked_until = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Account lockout expiration time'
    )

    is_active = models.BooleanField(
        default=True,
        help_text='Account active status'
    )

    is_staff = models.BooleanField(
        default=False,
        help_text='Admin panel access'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text='Account creation timestamp'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        help_text='Last update timestamp'
    )

    objects = UserManager()

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['email']

    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        ordering = ['-created_at']

    def __str__(self):
        return self.username

    def lock_account(self, duration_minutes=10):
        """
        Lock the account for specified duration

        Args:
            duration_minutes (int): Lockout duration in minutes (default: 10)
        """
        self.account_locked_until = timezone.now() + timedelta(minutes=duration_minutes)
        self.save()

    def unlock_account(self):
        """
        Unlock the account and reset failed login attempts
        """
        self.account_locked_until = None
        self.failed_login_attempts = 0
        self.save()

    def is_account_locked(self):
        """
        Check if account is currently locked

        Returns:
            bool: True if account is locked, False otherwise
        """
        if self.account_locked_until:
            if timezone.now() < self.account_locked_until:
                return True
            else:
                # Lock has expired, auto-unlock
                self.unlock_account()
                return False
        return False

    def increment_failed_login(self):
        """
        Increment failed login attempts counter
        If reaches 5 attempts, lock the account
        """
        self.failed_login_attempts += 1

        if self.failed_login_attempts >= 5:
            self.lock_account(duration_minutes=10)

        self.save()

    def reset_failed_login_attempts(self):
        """
        Reset failed login attempts counter (called on successful login)
        """
        self.failed_login_attempts = 0
        self.save()


class VerificationCode(models.Model):
    """
    Email Verification Code Model (6-digit code)

    Fields:
        email: EmailField (email address)
        code: CharField (6-digit code)
        created_at: DateTimeField (code creation time)
        expires_at: DateTimeField (code expiration time, 5 minutes)
        is_used: BooleanField (code usage status)
        attempts: IntegerField (for rate limiting - track how many codes sent)
    """

    email = models.EmailField(
        help_text='Email address'
    )

    code = models.CharField(
        max_length=6,
        help_text='6-digit verification code'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text='Code creation time'
    )

    expires_at = models.DateTimeField(
        help_text='Code expiration time'
    )

    is_used = models.BooleanField(
        default=False,
        help_text='Code usage status'
    )

    class Meta:
        verbose_name = 'Verification Code'
        verbose_name_plural = 'Verification Codes'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.email} - {self.code}"

    @staticmethod
    def generate_code():
        """
        Generate a random 6-digit verification code

        Returns:
            str: 6-digit code
        """
        return ''.join(secrets.choice(string.digits) for _ in range(6))

    def is_valid(self):
        """
        Check if verification code is still valid

        Returns:
            bool: True if valid, False otherwise
        """
        if self.is_used:
            return False

        if timezone.now() > self.expires_at:
            return False

        return True

    def mark_as_used(self):
        """
        Mark verification code as used
        """
        self.is_used = True
        self.save()

    @staticmethod
    def get_recent_codes_count(email, hours=1):
        """
        Get count of verification codes sent to an email in the last hour
        For rate limiting (max 5 per hour)

        Args:
            email (str): Email address
            hours (int): Time window in hours

        Returns:
            int: Count of codes sent
        """
        since = timezone.now() - timedelta(hours=hours)
        return VerificationCode.objects.filter(
            email=email,
            created_at__gte=since
        ).count()


class LoginAttempt(models.Model):
    """
    Failed Login Attempt Tracking Model

    Fields:
        email: EmailField (attempted email/username)
        ip_address: GenericIPAddressField (client IP)
        timestamp: DateTimeField (attempt timestamp)
        success: BooleanField (attempt success status)
    """

    email = models.EmailField(
        help_text='Attempted email/username'
    )

    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        help_text='Client IP address'
    )

    timestamp = models.DateTimeField(
        auto_now_add=True,
        help_text='Attempt timestamp'
    )

    success = models.BooleanField(
        default=False,
        help_text='Attempt success status'
    )

    class Meta:
        verbose_name = 'Login Attempt'
        verbose_name_plural = 'Login Attempts'
        ordering = ['-timestamp']

    def __str__(self):
        status = 'Success' if self.success else 'Failed'
        return f"{self.email} - {status} - {self.timestamp}"


class OAuth2FAToken(models.Model):
    """
    OAuth 2FA Token Model

    Used for email-based 2FA verification during OAuth login
    User receives email with Verify/Deny buttons

    Fields:
        user: ForeignKey to User
        token: CharField (unique verification token)
        created_at: DateTimeField (token creation time)
        expires_at: DateTimeField (token expiration time)
        is_verified: BooleanField (verification status)
        is_denied: BooleanField (denial status)
        is_used: BooleanField (token usage status)
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        help_text='User attempting OAuth login'
    )

    token = models.CharField(
        max_length=64,
        unique=True,
        help_text='Unique verification token'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text='Token creation timestamp'
    )

    expires_at = models.DateTimeField(
        help_text='Token expiration timestamp (10 minutes)'
    )

    is_verified = models.BooleanField(
        default=False,
        help_text='Verification status'
    )

    is_denied = models.BooleanField(
        default=False,
        help_text='Denial status'
    )

    is_used = models.BooleanField(
        default=False,
        help_text='Token usage status'
    )

    class Meta:
        verbose_name = 'OAuth 2FA Token'
        verbose_name_plural = 'OAuth 2FA Tokens'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.token[:8]}... - {'Verified' if self.is_verified else 'Pending'}"

    def is_valid(self):
        """
        Check if token is valid (not expired, not used)

        Returns:
            bool: True if valid, False otherwise
        """
        if self.is_used or self.is_verified or self.is_denied:
            return False

        if timezone.now() > self.expires_at:
            return False

        return True

    def verify(self):
        """
        Mark token as verified
        """
        self.is_verified = True
        self.is_used = True
        self.save()

    def deny(self):
        """
        Mark token as denied
        """
        self.is_denied = True
        self.is_used = True
        self.save()

    @staticmethod
    def generate_token():
        """
        Generate unique verification token

        Returns:
            str: 64-character hexadecimal token
        """
        return secrets.token_hex(32)

    @staticmethod
    def get_recent_failed_attempts(email, minutes=10):
        """
        Get count of recent failed login attempts for an email

        Args:
            email (str): Email address
            minutes (int): Time window in minutes

        Returns:
            int: Count of failed attempts
        """
        since = timezone.now() - timedelta(minutes=minutes)
        return LoginAttempt.objects.filter(
            email=email,
            success=False,
            timestamp__gte=since
        ).count()

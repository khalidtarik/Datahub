"""
Email Utility Functions for DataHub Authentication
"""

from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.utils.html import strip_tags


def send_verification_code_email(email, code):
    """
    Send verification code email

    Args:
        email (str): Recipient email address
        code (str): 6-digit verification code

    Returns:
        bool: True if email sent successfully, False otherwise
    """
    subject = 'Your DataHub Verification Code'

    # Plain text message
    message = f"""
Hello,

Your verification code is: {code}

This code will expire in 5 minutes.

If you didn't request this code, please ignore this email.

Best regards,
DataHub Team
"""

    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=False,
        )
        return True
    except Exception as e:
        print(f"Error sending verification code email: {e}")
        return False


def send_account_locked_email(user):
    """
    Send account locked notification email

    Args:
        user (User): User whose account was locked

    Returns:
        bool: True if email sent successfully, False otherwise
    """
    subject = 'Account Locked - DataHub'

    message = f"""
Hello {user.username},

Your DataHub account has been temporarily locked due to multiple failed login attempts.

Your account will automatically unlock in 10 minutes.

If you didn't attempt to log in, please contact our support team.

Best regards,
DataHub Team
"""

    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
        return True
    except Exception as e:
        print(f"Error sending account locked email: {e}")
        return False


def send_oauth_2fa_email(user, verify_url, deny_url):
    """
    Send OAuth 2FA verification email (Verify/Deny buttons)

    Args:
        user (User): User attempting to login via OAuth
        verify_url (str): URL to verify login
        deny_url (str): URL to deny login

    Returns:
        bool: True if email sent successfully, False otherwise
    """
    subject = 'Verify Your Login - DataHub'

    message = f"""
Hello {user.username},

Someone (hopefully you!) is trying to log in to your DataHub account via TestX OAuth.

Click one of the links below:

Verify Login: {verify_url}
Deny Login: {deny_url}

If you didn't attempt to log in, click "Deny" immediately.

Best regards,
DataHub Team
"""

    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
        return True
    except Exception as e:
        print(f"Error sending OAuth 2FA email: {e}")
        return False

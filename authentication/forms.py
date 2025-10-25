"""
Authentication Forms for DataHub
"""

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from .models import User


class RegistrationForm(UserCreationForm):
    """
    User Registration Form

    Fields:
        username: CharField (required)
        email: EmailField (required, must be Gmail/Test email)
        password1: CharField (required, min 8 characters)
        password2: CharField (required, must match password1)
    """

    username = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Username'
        })
    )

    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'email@gmail.com or email@test.com'
        })
    )

    password1 = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Password (min 8 characters)'
        })
    )

    password2 = forms.CharField(
        label='Confirm Password',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Confirm Password'
        })
    )

    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')

    def clean_email(self):
        """
        Validate email format (must be Gmail or Test email)

        Returns:
            str: Cleaned email

        Raises:
            ValidationError: If email is not Gmail/Test email
        """
        email = self.cleaned_data.get('email')

        # Check if email is Gmail or Test email
        if not (email.endswith('@gmail.com') or email.endswith('@test.com')):
            raise ValidationError('Only Gmail or Test email addresses are allowed')

        # Check if email already exists
        if User.objects.filter(email=email).exists():
            raise ValidationError('This email address is already registered')

        return email

    def clean_username(self):
        """
        Validate username is unique

        Returns:
            str: Cleaned username

        Raises:
            ValidationError: If username already exists
        """
        username = self.cleaned_data.get('username')

        if User.objects.filter(username=username).exists():
            raise ValidationError('This username is already taken')

        return username


class LoginForm(forms.Form):
    """
    User Login Form

    Fields:
        username: CharField (email or username)
        password: CharField (password)
    """

    username = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Username or Email'
        })
    )

    password = forms.CharField(
        required=True,
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Password'
        })
    )


class VerificationCodeForm(forms.Form):
    """
    Email Verification Code Form

    Fields:
        code: CharField (6-digit code)
    """

    code = forms.CharField(
        max_length=6,
        min_length=6,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '000000',
            'maxlength': '6',
            'pattern': '[0-9]{6}',
            'inputmode': 'numeric'
        })
    )

    def clean_code(self):
        """
        Validate code is 6 digits

        Returns:
            str: Cleaned code

        Raises:
            ValidationError: If code is not 6 digits
        """
        code = self.cleaned_data.get('code')

        if not code.isdigit():
            raise ValidationError('Code must be 6 digits')

        if len(code) != 6:
            raise ValidationError('Code must be exactly 6 digits')

        return code

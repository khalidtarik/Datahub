"""
Authentication Views for DataHub
"""

from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta
from django.http import JsonResponse

from .forms import RegistrationForm, LoginForm, VerificationCodeForm
from .models import User, VerificationCode, LoginAttempt, OAuth2FAToken
from .email_utils import send_verification_code_email, send_account_locked_email, send_oauth_2fa_email


def get_client_ip(request):
    """
    Get client IP address from request

    Args:
        request: Django request object

    Returns:
        str: Client IP address
    """
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def register_view(request):
    """
    User Registration View

    GET: Display registration form
    POST: Process registration, generate verification code, send email

    Flow:
        1. User fills registration form (username, email, password)
        2. System validates form
        3. Generate 6-digit verification code
        4. Send verification code to email
        5. Store email in session
        6. Redirect to verification page
    """
    if request.user.is_authenticated:
        return redirect('core:home')

    if request.method == 'POST':
        form = RegistrationForm(request.POST)

        if form.is_valid():
            # Check rate limiting (max 5 codes per hour)
            email = form.cleaned_data['email']
            codes_count = VerificationCode.get_recent_codes_count(email, hours=1)

            if codes_count >= 5:
                messages.error(
                    request,
                    'Maximum verification code requests reached. Please try again in 1 hour.'
                )
                return render(request, 'authentication/register.html', {'form': form})

            # Save user data in session (don't create user yet)
            request.session['registration_data'] = {
                'username': form.cleaned_data['username'],
                'email': form.cleaned_data['email'],
                'password': form.cleaned_data['password1'],
            }

            # Generate verification code
            code = VerificationCode.generate_code()
            expires_at = timezone.now() + timedelta(minutes=5)

            # Save verification code
            verification_code = VerificationCode.objects.create(
                email=email,
                code=code,
                expires_at=expires_at
            )

            # Send verification email
            email_sent = send_verification_code_email(email, code)

            if email_sent:
                # Store verification code ID in session
                request.session['verification_code_id'] = verification_code.id

                messages.success(
                    request,
                    f'A 6-digit verification code has been sent to {email}'
                )
                return redirect('authentication:verify')
            else:
                messages.error(
                    request,
                    'Failed to send verification email. Please try again.'
                )

    else:
        form = RegistrationForm()

    return render(request, 'authentication/register.html', {'form': form})


def verify_view(request):
    """
    Email Verification View

    GET: Display verification code form with countdown timer
    POST: Verify code and create user account

    Flow:
        1. User enters 6-digit code
        2. System validates code (not expired, not used, matches)
        3. Create user account
        4. Mark code as used
        5. Redirect to home page
    """
    # Check if user has registration data in session
    if 'registration_data' not in request.session or 'verification_code_id' not in request.session:
        # If user is already authenticated, redirect to home (session was cleaned up after successful registration)
        if request.user.is_authenticated:
            return redirect('core:home')
        messages.error(request, 'Invalid verification session. Please register again.')
        return redirect('authentication:register')

    verification_code_id = request.session['verification_code_id']

    try:
        verification_code = VerificationCode.objects.get(id=verification_code_id)
    except VerificationCode.DoesNotExist:
        messages.error(request, 'Verification code not found. Please register again.')
        return redirect('authentication:register')

    # Check if code has expired
    if not verification_code.is_valid():
        messages.error(request, 'Verification code has expired. Please register again.')
        # Clean up session
        del request.session['registration_data']
        del request.session['verification_code_id']
        return redirect('authentication:register')

    if request.method == 'POST':
        form = VerificationCodeForm(request.POST)

        if form.is_valid():
            entered_code = form.cleaned_data['code']

            # Verify code
            if entered_code == verification_code.code:
                # Mark code as used
                verification_code.mark_as_used()

                # Get registration data from session
                registration_data = request.session['registration_data']

                # Create user account
                user = User.objects.create_user(
                    username=registration_data['username'],
                    email=registration_data['email'],
                    password=registration_data['password']
                )

                # Clean up session data
                try:
                    del request.session['registration_data']
                    del request.session['verification_code_id']
                except KeyError:
                    pass

                # Automatically log in the user
                login(request, user, backend='django.contrib.auth.backends.ModelBackend')

                messages.success(
                    request,
                    f'Welcome to DataHub, {user.username}! Your account has been created successfully.'
                )
                return redirect('core:home')
            else:
                messages.error(request, 'Invalid verification code. Please try again.')

    else:
        form = VerificationCodeForm()

    # Calculate remaining time for countdown
    time_remaining = int((verification_code.expires_at - timezone.now()).total_seconds())

    context = {
        'form': form,
        'email': verification_code.email,
        'time_remaining': max(0, time_remaining)
    }

    return render(request, 'authentication/verify.html', context)


def resend_code_view(request):
    """
    Resend Verification Code (AJAX endpoint)

    POST: Generate new code and send email

    Returns:
        JSON: Success status and message
    """
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Invalid request method'})

    # Check if user has registration data in session
    if 'registration_data' not in request.session:
        return JsonResponse({'success': False, 'message': 'Invalid session'})

    email = request.session['registration_data']['email']

    # Check rate limiting (max 5 codes per hour)
    codes_count = VerificationCode.get_recent_codes_count(email, hours=1)

    if codes_count >= 5:
        return JsonResponse({
            'success': False,
            'message': 'Maximum code requests reached. Try again in 1 hour.'
        })

    # Generate new verification code
    code = VerificationCode.generate_code()
    expires_at = timezone.now() + timedelta(minutes=5)

    # Save verification code
    verification_code = VerificationCode.objects.create(
        email=email,
        code=code,
        expires_at=expires_at
    )

    # Send verification email
    email_sent = send_verification_code_email(email, code)

    if email_sent:
        # Update session with new verification code ID
        request.session['verification_code_id'] = verification_code.id

        return JsonResponse({
            'success': True,
            'message': 'New verification code sent!',
            'time_remaining': 300  # 5 minutes in seconds
        })
    else:
        return JsonResponse({
            'success': False,
            'message': 'Failed to send email. Please try again.'
        })


def login_view(request):
    """
    User Login View

    GET: Display login form
    POST: Process login with lockout protection

    Flow:
        1. User enters username/email and password
        2. System checks if account is locked
        3. Authenticate user
        4. Track login attempt (success/failure)
        5. If failed 5 times, lock account for 10 minutes
        6. If success, reset failed attempts and login
    """
    if request.user.is_authenticated:
        return redirect('core:home')

    if request.method == 'POST':
        form = LoginForm(request.POST)

        if form.is_valid():
            username_or_email = form.cleaned_data['username']
            password = form.cleaned_data['password']
            client_ip = get_client_ip(request)

            # Try to find user by username or email
            try:
                if '@' in username_or_email:
                    user = User.objects.get(email=username_or_email)
                else:
                    user = User.objects.get(username=username_or_email)

                # Check if account is locked
                if user.is_account_locked():
                    # Calculate remaining lock time
                    time_remaining = int((user.account_locked_until - timezone.now()).total_seconds() / 60)

                    messages.error(
                        request,
                        f'Account locked due to multiple failed login attempts. '
                        f'Please try again in {time_remaining} minutes.'
                    )

                    # Log failed attempt
                    LoginAttempt.objects.create(
                        email=username_or_email,
                        ip_address=client_ip,
                        success=False
                    )

                    return render(request, 'authentication/login.html', {'form': form})

                # Authenticate user
                auth_user = authenticate(request, username=user.username, password=password)

                if auth_user is not None:
                    # Successful login
                    login(request, auth_user)

                    # Reset failed login attempts
                    user.reset_failed_login_attempts()

                    # Log successful attempt
                    LoginAttempt.objects.create(
                        email=username_or_email,
                        ip_address=client_ip,
                        success=True
                    )

                    messages.success(request, f'Welcome back, {user.username}!')
                    return redirect('core:home')
                else:
                    # Failed login - increment counter
                    user.increment_failed_login()

                    # Log failed attempt
                    LoginAttempt.objects.create(
                        email=username_or_email,
                        ip_address=client_ip,
                        success=False
                    )

                    # Check if account was just locked
                    if user.is_account_locked():
                        # Send notification email
                        send_account_locked_email(user)

                        messages.error(
                            request,
                            'Account locked due to multiple failed login attempts. '
                            'You will receive an email notification. Account will unlock in 10 minutes.'
                        )
                    else:
                        remaining_attempts = 5 - user.failed_login_attempts
                        messages.error(
                            request,
                            f'Invalid password. {remaining_attempts} attempts remaining before account lockout.'
                        )

            except User.DoesNotExist:
                # User not found
                messages.error(request, 'Invalid username/email or password.')

                # Log failed attempt
                LoginAttempt.objects.create(
                    email=username_or_email,
                    ip_address=client_ip,
                    success=False
                )

    else:
        form = LoginForm()

    return render(request, 'authentication/login.html', {'form': form})


@login_required
def logout_view(request):
    """
    User Logout View

    POST: Logout user and redirect to login page
    """
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('authentication:login')


def oauth_login_view(request):
    """
    OAuth Login Initiation View

    GET: Simulate OAuth flow with email 2FA

    Flow:
        1. Get user's email from session (simulated OAuth response)
        2. Check if user exists
        3. If user doesn't exist, create TestX user
        4. Generate 2FA token
        5. Send email with Verify/Deny buttons
        6. Redirect to waiting page
    """
    if request.user.is_authenticated:
        return redirect('core:home')

    # For demonstration, we'll use a simple form to simulate OAuth
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()

        if not email:
            messages.error(request, 'Email is required')
            return redirect('authentication:login')

        # Validate email format
        if not (email.endswith('@gmail.com') or email.endswith('@test.com')):
            messages.error(request, 'Only Gmail or Test email addresses are allowed')
            return redirect('authentication:login')

        try:
            # Try to find user by email
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            # Create new TestX user
            username = email.split('@')[0] + '_testx'

            # Ensure username is unique
            base_username = username
            counter = 1
            while User.objects.filter(username=username).exists():
                username = f"{base_username}{counter}"
                counter += 1

            user = User.objects.create_user(
                username=username,
                email=email,
                password=User.objects.make_random_password(32),  # Random password (OAuth user)
                is_testx_user=True
            )

        # Generate 2FA token
        token = OAuth2FAToken.generate_token()
        expires_at = timezone.now() + timedelta(minutes=10)

        oauth_token = OAuth2FAToken.objects.create(
            user=user,
            token=token,
            expires_at=expires_at
        )

        # Build verification URLs
        verify_url = request.build_absolute_uri(
            f"/auth/oauth-verify/{token}/"
        )
        deny_url = request.build_absolute_uri(
            f"/auth/oauth-deny/{token}/"
        )

        # Send 2FA email
        email_sent = send_oauth_2fa_email(user, verify_url, deny_url)

        if email_sent:
            # Store token ID in session
            request.session['oauth_token_id'] = oauth_token.id

            messages.success(
                request,
                f'Verification email sent to {email}. Please check your inbox.'
            )
            return redirect('authentication:oauth_waiting')
        else:
            messages.error(request, 'Failed to send verification email. Please try again.')
            return redirect('authentication:login')

    # GET request - show OAuth login form
    return render(request, 'authentication/oauth_login.html')


def oauth_waiting_view(request):
    """
    OAuth 2FA Waiting View

    Display waiting page while user verifies email

    Uses AJAX polling to check verification status
    """
    if 'oauth_token_id' not in request.session:
        messages.error(request, 'Invalid OAuth session')
        return redirect('authentication:login')

    oauth_token_id = request.session['oauth_token_id']

    try:
        oauth_token = OAuth2FAToken.objects.get(id=oauth_token_id)
    except OAuth2FAToken.DoesNotExist:
        messages.error(request, 'Invalid OAuth token')
        return redirect('authentication:login')

    # Check if token has expired
    if not oauth_token.is_valid():
        messages.error(request, 'Verification link has expired. Please try again.')
        del request.session['oauth_token_id']
        return redirect('authentication:login')

    context = {
        'email': oauth_token.user.email,
        'time_remaining': int((oauth_token.expires_at - timezone.now()).total_seconds())
    }

    return render(request, 'authentication/oauth_waiting.html', context)


def oauth_check_status_view(request):
    """
    OAuth 2FA Status Check (AJAX endpoint)

    GET: Check if token has been verified or denied

    Returns:
        JSON: Status (verified/denied/pending/expired)
    """
    if 'oauth_token_id' not in request.session:
        return JsonResponse({'status': 'error', 'message': 'Invalid session'})

    oauth_token_id = request.session['oauth_token_id']

    try:
        oauth_token = OAuth2FAToken.objects.get(id=oauth_token_id)
    except OAuth2FAToken.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Invalid token'})

    if oauth_token.is_verified:
        return JsonResponse({'status': 'verified'})
    elif oauth_token.is_denied:
        return JsonResponse({'status': 'denied'})
    elif not oauth_token.is_valid():
        return JsonResponse({'status': 'expired'})
    else:
        return JsonResponse({'status': 'pending'})


def oauth_verify_view(request, token):
    """
    OAuth 2FA Verify View

    GET: Verify token and login user

    Flow:
        1. Validate token
        2. Mark as verified
        3. Login user
        4. Redirect to home
    """
    try:
        oauth_token = OAuth2FAToken.objects.get(token=token)
    except OAuth2FAToken.DoesNotExist:
        messages.error(request, 'Invalid verification link')
        return redirect('authentication:login')

    # Check if token is valid
    if not oauth_token.is_valid():
        messages.error(request, 'Verification link has expired or has already been used')
        return redirect('authentication:login')

    # Verify token
    oauth_token.verify()

    # Login user
    login(request, oauth_token.user, backend='django.contrib.auth.backends.ModelBackend')

    # Clean up session
    if 'oauth_token_id' in request.session:
        del request.session['oauth_token_id']

    messages.success(request, f'Welcome back, {oauth_token.user.username}!')
    return redirect('core:home')


def oauth_deny_view(request, token):
    """
    OAuth 2FA Deny View

    GET: Deny token and show security message

    Flow:
        1. Validate token
        2. Mark as denied
        3. Show security message
        4. Redirect to login
    """
    try:
        oauth_token = OAuth2FAToken.objects.get(token=token)
    except OAuth2FAToken.DoesNotExist:
        messages.error(request, 'Invalid denial link')
        return redirect('authentication:login')

    # Check if token is valid
    if not oauth_token.is_valid():
        messages.error(request, 'Denial link has expired or has already been used')
        return redirect('authentication:login')

    # Deny token
    oauth_token.deny()

    # Clean up session
    if 'oauth_token_id' in request.session:
        del request.session['oauth_token_id']

    messages.warning(
        request,
        'Login attempt denied. If you did not request this, your account is secure.'
    )
    return redirect('authentication:login')

"""
Django Admin Configuration for Authentication App
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, VerificationCode, LoginAttempt, OAuth2FAToken


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """
    Admin interface for User model
    """
    list_display = ('username', 'email', 'is_testx_user', 'failed_login_attempts', 'is_active', 'is_staff', 'created_at')
    list_filter = ('is_staff', 'is_active', 'is_testx_user', 'created_at')
    search_fields = ('username', 'email')
    ordering = ('-created_at',)

    fieldsets = (
        (None, {'fields': ('username', 'email', 'password')}),
        ('User Type', {'fields': ('is_testx_user',)}),
        ('Account Security', {'fields': ('failed_login_attempts', 'account_locked_until')}),
        ('Status', {'fields': ('is_active',)}),
        ('Permissions', {'fields': ('is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'created_at', 'updated_at')}),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'password1', 'password2', 'is_staff', 'is_active'),
        }),
    )

    readonly_fields = ('created_at', 'updated_at')


@admin.register(VerificationCode)
class VerificationCodeAdmin(admin.ModelAdmin):
    """
    Admin interface for VerificationCode model
    """
    list_display = ('email', 'code', 'is_used', 'created_at', 'expires_at')
    list_filter = ('is_used', 'created_at')
    search_fields = ('email', 'code')
    ordering = ('-created_at',)
    readonly_fields = ('created_at', 'expires_at')


@admin.register(LoginAttempt)
class LoginAttemptAdmin(admin.ModelAdmin):
    """
    Admin interface for LoginAttempt model
    """
    list_display = ('email', 'ip_address', 'success', 'timestamp')
    list_filter = ('success', 'timestamp')
    search_fields = ('email', 'ip_address')
    ordering = ('-timestamp',)
    readonly_fields = ('timestamp',)


@admin.register(OAuth2FAToken)
class OAuth2FATokenAdmin(admin.ModelAdmin):
    """
    Admin interface for OAuth2FAToken model
    """
    list_display = ('user', 'token_display', 'is_verified', 'is_denied', 'is_used', 'created_at', 'expires_at')
    list_filter = ('is_verified', 'is_denied', 'is_used', 'created_at')
    search_fields = ('user__username', 'user__email', 'token')
    ordering = ('-created_at',)
    readonly_fields = ('created_at', 'expires_at')

    def token_display(self, obj):
        return f"{obj.token[:16]}..."
    token_display.short_description = 'Token'

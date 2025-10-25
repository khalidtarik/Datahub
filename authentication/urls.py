"""
URL Configuration for Authentication App
"""

from django.urls import path
from . import views

app_name = 'authentication'

urlpatterns = [
    path('register/', views.register_view, name='register'),
    path('verify/', views.verify_view, name='verify'),
    path('resend-code/', views.resend_code_view, name='resend_code'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # OAuth 2FA Routes
    path('oauth-login/', views.oauth_login_view, name='oauth_login'),
    path('oauth-waiting/', views.oauth_waiting_view, name='oauth_waiting'),
    path('oauth-check-status/', views.oauth_check_status_view, name='oauth_check_status'),
    path('oauth-verify/<str:token>/', views.oauth_verify_view, name='oauth_verify'),
    path('oauth-deny/<str:token>/', views.oauth_deny_view, name='oauth_deny'),
]

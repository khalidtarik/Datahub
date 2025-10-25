"""
URL Configuration for Analytics App
"""

from django.urls import path
from . import views

app_name = 'analytics'

urlpatterns = [
    # Placeholder URL - will be implemented later
    path('dashboard/', views.dashboard_view, name='dashboard'),
]

"""
Analytics Views (Placeholder)
"""

from django.shortcuts import render
from django.contrib.auth.decorators import login_required


@login_required
def dashboard_view(request):
    """Placeholder for analytics dashboard view"""
    return render(request, 'analytics/dashboard.html')

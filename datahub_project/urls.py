"""
URL configuration for datahub_project project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('core.urls')),
    path('auth/', include('authentication.urls')),
    path('files/', include('files.urls')),
    path('analytics/', include('analytics.urls')),
    path('oauth/', include('oauth2_provider.urls', namespace='oauth2_provider')),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

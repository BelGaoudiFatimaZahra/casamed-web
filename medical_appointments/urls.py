"""
URL configuration for medical_appointments project.
"""
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

urlpatterns = [
    path('', include('medical.urls')),
    path('admin/', admin.site.urls),
]

# Servir les fichiers media en developpement
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

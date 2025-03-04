from django.contrib import admin
from django.urls import path, re_path, include
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from django.conf.urls.static import static

admin.site.site_header = _("Ironbase Portal")
admin.site.index_title = _("IronBase")

CURRENT_API_VERSION = 'v1'

urlpatterns = [
    path('admin/', admin.site.urls),
    re_path(r'^i18n/', include('django.conf.urls.i18n')),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    
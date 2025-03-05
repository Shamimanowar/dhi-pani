from django.contrib import admin
from django.urls import path, re_path, include, reverse_lazy
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic.base import RedirectView

admin.site.site_header = _("Ironbase Portal")
admin.site.index_title = _("IronBase")

CURRENT_API_VERSION = 'v1'

urlpatterns = [
    re_path(r'^$', RedirectView.as_view(url=reverse_lazy('admin:index'))), # magica! ;),
    path('admin/', admin.site.urls),
    re_path(r'^i18n/', include('django.conf.urls.i18n')),
    
    # App URLS
    path(f'{CURRENT_API_VERSION}/core/', include('core.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    
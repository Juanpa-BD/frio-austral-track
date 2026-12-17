from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("paginas.urls")),
    path("flota/", include("flota.urls")),
    path("despachos/", include("despachos.urls")),
    path("reportes/", include("reportes.urls")),
    path("configuracion/", include("configuracion.urls")),
    path("api/logistica/", include("logistica.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
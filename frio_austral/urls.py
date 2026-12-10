from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("paginas.urls")),
    path("flota/", include("flota.urls")),
    path("despachos/", include("despachos.urls")),
    path("reportes/", include("reportes.urls")),
    path("configuracion/", include("configuracion.urls")),
]
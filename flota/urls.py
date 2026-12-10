from django.urls import path

from .views import (
    CamionCreateView,
    CamionDeleteView,
    CamionListView,
    CamionUpdateView,
    DashboardOperativoView,
    DespacharAuxilioRutaView,
    RegistrarLecturaTermicaView,
)

app_name = "flota"

urlpatterns = [
    path("dashboard/", DashboardOperativoView.as_view(), name="dashboard"),
    path("camiones/", CamionListView.as_view(), name="camion_lista"),
    path("camiones/nuevo/", CamionCreateView.as_view(), name="camion_crear"),
    path("camiones/<int:pk>/editar/", CamionUpdateView.as_view(), name="camion_editar"),
    path("camiones/<int:pk>/eliminar/", CamionDeleteView.as_view(), name="camion_eliminar"),
    path("camiones/<int:pk>/lectura/", RegistrarLecturaTermicaView.as_view(), name="camion_lectura"),
    path("camiones/<int:pk>/auxilio/", DespacharAuxilioRutaView.as_view(), name="camion_auxilio"),
]
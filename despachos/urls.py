from django.urls import path

from .views import (
    AprobarDespachoView,
    CambiarEstadoRutaDespachoView,
    DespachoCreateView,
    DespachoDeleteView,
    DespachoListView,
    DespachoUpdateView,
    PortalClienteView,
    RechazarDespachoView,
    SeguimientoDespachoClienteView,
    ConfirmarEntregaDespachoView,
)

app_name = "despachos"

urlpatterns = [
    path("", DespachoListView.as_view(), name="lista"),
    path("nuevo/", DespachoCreateView.as_view(), name="crear"),
    path("<int:pk>/editar/", DespachoUpdateView.as_view(), name="editar"),
    path("<int:pk>/eliminar/", DespachoDeleteView.as_view(), name="eliminar"),
    path("<int:pk>/aprobar/", AprobarDespachoView.as_view(), name="aprobar"),
    path("<int:pk>/rechazar/", RechazarDespachoView.as_view(), name="rechazar"),
    path("<int:pk>/estado-ruta/", CambiarEstadoRutaDespachoView.as_view(), name="estado_ruta"),
    path("portal-cliente/", PortalClienteView.as_view(), name="portal_cliente"),
    path("portal-cliente/<int:pk>/", SeguimientoDespachoClienteView.as_view(), name="seguimiento_cliente"),
    path("<int:pk>/confirmar-entrega/", ConfirmarEntregaDespachoView.as_view(), name="confirmar_entrega"),
]
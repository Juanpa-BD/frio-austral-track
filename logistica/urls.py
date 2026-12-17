from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .auth_views import LoginJWTView, LogoutJWTView, RefreshJWTView
from .views import (
    CargaLogisticaViewSet,
    DashboardLogisticaView,
    PerfilLogisticaViewSet,
    RutaLogisticaViewSet,
    VehiculoLogisticaViewSet,
    ViajeLogisticaViewSet,
)

router = DefaultRouter()
router.register(r"perfiles", PerfilLogisticaViewSet, basename="logistica-perfil")
router.register(r"vehiculos", VehiculoLogisticaViewSet, basename="logistica-vehiculo")
router.register(r"rutas", RutaLogisticaViewSet, basename="logistica-ruta")
router.register(r"cargas", CargaLogisticaViewSet, basename="logistica-carga")
router.register(r"viajes", ViajeLogisticaViewSet, basename="logistica-viaje")

urlpatterns = [
    path("auth/login/", LoginJWTView.as_view(), name="jwt_login"),
    path("auth/refresh/", RefreshJWTView.as_view(), name="jwt_refresh"),
    path("auth/logout/", LogoutJWTView.as_view(), name="jwt_logout"),
    path("dashboard/", DashboardLogisticaView.as_view(), name="logistica_dashboard"),
    path("", include(router.urls)),
]
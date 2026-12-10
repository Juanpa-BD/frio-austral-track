from django.urls import path

from .views import (
    CambiarTemaView,
    InicioRolView,
    LoginUsuarioView,
    LogoutUsuarioView,
    RegistroUsuarioView,
    SoloAdministracionDemoView,
)

urlpatterns = [
    path("", InicioRolView.as_view(), name="inicio"),
    path("login/", LoginUsuarioView.as_view(), name="login"),
    path("logout/", LogoutUsuarioView.as_view(), name="logout"),
    path("registro/", RegistroUsuarioView.as_view(), name="registro"),
    path("cambiar-tema/", CambiarTemaView.as_view(), name="cambiar_tema"),
    path("zona-admin/", SoloAdministracionDemoView.as_view(), name="zona_admin"),
]
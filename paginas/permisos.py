from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied

ROL_ADMINISTRADOR = "Administrador"
ROL_GERENCIA = "Gerencia"
ROL_CONDUCTOR = "Conductor"
ROL_CLIENTE = "Cliente"

ROLES_SISTEMA = (
    ROL_ADMINISTRADOR,
    ROL_GERENCIA,
    ROL_CONDUCTOR,
    ROL_CLIENTE,
)

ROLES_REGISTRO_PUBLICO = (
    (ROL_CLIENTE, "Cliente (Portal comercial y seguimiento)"),
    (ROL_CONDUCTOR, "Conductor (Operación en ruta y entregas)"),
)


def tiene_rol(user, *roles):
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    nombres_grupos = set(user.groups.values_list("name", flat=True))
    return any(rol in nombres_grupos for rol in roles)


def es_admin(user):
    return tiene_rol(user, ROL_ADMINISTRADOR)


def es_gerencia(user):
    return tiene_rol(user, ROL_GERENCIA)


def es_conductor(user):
    return tiene_rol(user, ROL_CONDUCTOR)


def es_cliente(user):
    return tiene_rol(user, ROL_CLIENTE)


class RolRequeridoMixin(LoginRequiredMixin, UserPassesTestMixin):
    roles_permitidos = ()
    raise_exception = True

    def test_func(self):
        return tiene_rol(self.request.user, *self.roles_permitidos)

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return super().handle_no_permission()
        raise PermissionDenied("No tienes permisos para acceder a esta sección.")
from rest_framework.permissions import BasePermission

from .models import PerfilLogistica, RolUsuarioLogistica, ViajeLogistica


def obtener_rol_logistica(user):
    if not user or not user.is_authenticated:
        return None
    perfil = getattr(user, "perfil_logistica", None)
    if perfil and perfil.rol:
        return perfil.rol
    if user.is_superuser:
        return RolUsuarioLogistica.ADMINISTRADOR
    return None


class EsAdministrador(BasePermission):
    message = "Solo los usuarios con rol Administrador pueden realizar esta acción."

    def has_permission(self, request, view):
        return obtener_rol_logistica(request.user) == RolUsuarioLogistica.ADMINISTRADOR


class EsAdminOEncargadoOperaciones(BasePermission):
    message = "Solo Administrador o Encargado de operaciones puede acceder o modificar este recurso."

    def has_permission(self, request, view):
        rol = obtener_rol_logistica(request.user)
        return rol in {
            RolUsuarioLogistica.ADMINISTRADOR,
            RolUsuarioLogistica.ENCARGADO_OPERACIONES,
        }


class PermisoViajesAnexoA(BasePermission):
    message = "No tiene permisos suficientes sobre este viaje o rol logístico."

    def has_permission(self, request, view):
        rol = obtener_rol_logistica(request.user)
        if rol in {
            RolUsuarioLogistica.ADMINISTRADOR,
            RolUsuarioLogistica.ENCARGADO_OPERACIONES,
        }:
            return True
        if rol == RolUsuarioLogistica.CONDUCTOR:
            if getattr(view, "action", None) == "cambiar_estado":
                return True
            return request.method in {"GET", "HEAD", "OPTIONS"}
        return False

    def has_object_permission(self, request, view, obj):
        rol = obtener_rol_logistica(request.user)
        if rol in {
            RolUsuarioLogistica.ADMINISTRADOR,
            RolUsuarioLogistica.ENCARGADO_OPERACIONES,
        }:
            return True
        if rol == RolUsuarioLogistica.CONDUCTOR and isinstance(obj, ViajeLogistica):
            if getattr(view, "action", None) == "cambiar_estado":
                return obj.conductor_id == request.user.id
            return obj.conductor_id == request.user.id and request.method in {"GET", "HEAD", "OPTIONS"}
        return False
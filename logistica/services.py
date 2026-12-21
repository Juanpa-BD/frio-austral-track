from decimal import Decimal
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import (
    CargaLogistica,
    PerfilLogistica,
    RolUsuarioLogistica,
    VehiculoLogistica,
    ViajeLogistica,
)


class ServicioLogisticaAnexoA:
    ESTADOS_ACTIVOS_SOLAPE = [
        ViajeLogistica.EstadoViaje.PROGRAMADO,
        ViajeLogistica.EstadoViaje.EN_CURSO,
    ]

    @staticmethod
    def validar_vehiculo_disponible(vehiculo: VehiculoLogistica) -> None:
        if (
            not vehiculo.activo
            or vehiculo.estado_disponibilidad != VehiculoLogistica.EstadoDisponibilidad.DISPONIBLE
        ):
            raise ValidationError(
                f"RN-A02: El vehículo {vehiculo.codigo_interno} no está disponible "
                f"(estado actual: {vehiculo.get_estado_disponibilidad_display()})."
            )

    @classmethod
    def validar_sin_solapamiento(
        cls,
        vehiculo: VehiculoLogistica,
        conductor,
        fecha_inicio,
        fecha_fin,
        viaje_id_excluir: int | None = None,
    ) -> None:
        if fecha_fin <= fecha_inicio:
            raise ValidationError(
                "La fecha y hora de llegada estimada debe ser posterior a la salida programada."
            )

        qs_base = ViajeLogistica.objects.filter(
            estado__in=cls.ESTADOS_ACTIVOS_SOLAPE,
            fecha_salida_programada__lt=fecha_fin,
            fecha_llegada_estimada__gt=fecha_inicio,
        )
        if viaje_id_excluir:
            qs_base = qs_base.exclude(pk=viaje_id_excluir)

        if qs_base.filter(vehiculo=vehiculo).exists():
            raise ValidationError(
                f"RN-A03: El vehículo {vehiculo.codigo_interno} ya tiene un viaje en ese rango horario."
            )

        if qs_base.filter(conductor=conductor).exists():
            raise ValidationError(
                f"RN-A03: El conductor {conductor.username} ya tiene un viaje asignado en ese rango horario."
            )

    @staticmethod
    def validar_capacidad_cargas(vehiculo: VehiculoLogistica, cargas_queryset) -> Decimal:
        peso_total = sum((c.peso_kg for c in cargas_queryset), Decimal("0.00"))
        if peso_total > vehiculo.capacidad_max_kg:
            raise ValidationError(
                f"RN-A04: El peso total de las cargas ({peso_total} kg) supera la capacidad "
                f"máxima del vehículo {vehiculo.codigo_interno} ({vehiculo.capacidad_max_kg} kg)."
            )
        return peso_total

    @classmethod
    def cambiar_estado_viaje(
        cls, viaje: ViajeLogistica, nuevo_estado: str, usuario_actor
    ) -> ViajeLogistica:
        estado_actual = viaje.estado

        if nuevo_estado == estado_actual:
            return viaje

        if estado_actual == ViajeLogistica.EstadoViaje.FINALIZADO:
            raise ValidationError(
                "RN-A07: Un viaje finalizado no puede cambiar a otro estado ni revertirse."
            )

        if estado_actual == ViajeLogistica.EstadoViaje.CANCELADO:
            raise ValidationError(
                "RN-A06: Un viaje cancelado no puede reactivarse."
            )

        # Conductor solo puede operar sus propios viajes (RN-A08)
        perfil = getattr(usuario_actor, "perfil_logistica", None)
        if perfil and perfil.rol == RolUsuarioLogistica.CONDUCTOR:
            if viaje.conductor_id != usuario_actor.id:
                raise ValidationError(
                    "RN-A08: Solo puedes actualizar viajes que tengas asignados."
                )
            if nuevo_estado not in [
                ViajeLogistica.EstadoViaje.EN_CURSO,
                ViajeLogistica.EstadoViaje.FINALIZADO,
            ]:
                raise ValidationError(
                    "RN-A06: El conductor solo puede iniciar o finalizar viajes asignados."
                )

        if nuevo_estado == ViajeLogistica.EstadoViaje.EN_CURSO:
            if estado_actual != ViajeLogistica.EstadoViaje.PROGRAMADO:
                raise ValidationError(
                    "RN-A06: Solo un viaje programado puede pasar a estado 'en_curso'."
                )
            if not viaje.vehiculo_id or not viaje.conductor_id or not viaje.ruta_id:
                raise ValidationError(
                    "RN-A05: El viaje debe tener vehículo, conductor y ruta antes de iniciar."
                )
            if not viaje.ruta.activa:
                raise ValidationError(
                    "RN-A05: La ruta asignada al viaje no se encuentra activa."
                )
            if viaje.cargas.count() < 1:
                raise ValidationError(
                    "RN-A05: El viaje debe tener al menos una carga asignada antes de iniciar."
                )
            cls.validar_vehiculo_disponible(viaje.vehiculo)
            cls.validar_capacidad_cargas(viaje.vehiculo, viaje.cargas.all())
            if not viaje.fecha_inicio_real:
                viaje.fecha_inicio_real = timezone.now()
            viaje.cargas.update(estado=CargaLogistica.EstadoCarga.ASIGNADA)

        elif nuevo_estado == ViajeLogistica.EstadoViaje.FINALIZADO:
            if estado_actual != ViajeLogistica.EstadoViaje.EN_CURSO:
                raise ValidationError(
                    "RN-A06: Solo un viaje 'en_curso' puede pasar a 'finalizado'."
                )
            if not viaje.fecha_fin_real:
                viaje.fecha_fin_real = timezone.now()
            viaje.cargas.update(estado=CargaLogistica.EstadoCarga.ENTREGADA)

        elif nuevo_estado == ViajeLogistica.EstadoViaje.CANCELADO:
            if estado_actual != ViajeLogistica.EstadoViaje.PROGRAMADO:
                raise ValidationError(
                    "RN-A06: Solo se pueden cancelar viajes que aún no hayan iniciado ('programado')."
                )
            for carga in viaje.cargas.filter(estado=CargaLogistica.EstadoCarga.ASIGNADA):
                tiene_otro_viaje_activo = (
                    carga.viajes.exclude(pk=viaje.pk)
                    .filter(estado__in=cls.ESTADOS_ACTIVOS_SOLAPE)
                    .exists()
                )
                if not tiene_otro_viaje_activo:
                    carga.estado = CargaLogistica.EstadoCarga.DISPONIBLE
                    carga.save(update_fields=["estado"])
        else:
            raise ValidationError("Estado de viaje no válido.")

        viaje.estado = nuevo_estado
        viaje.save()
        return viaje

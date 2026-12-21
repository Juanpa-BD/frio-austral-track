from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import (
    CargaLogistica,
    PerfilLogistica,
    RolUsuarioLogistica,
    RutaLogistica,
    VehiculoLogistica,
    ViajeLogistica,
)
from .services import ServicioLogisticaAnexoA

User = get_user_model()


class PerfilLogisticaSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="usuario.username", read_only=True)
    email = serializers.EmailField(source="usuario.email", read_only=True)
    rol_display = serializers.CharField(source="get_rol_display", read_only=True)
    sede_display = serializers.CharField(source="get_sede_display", read_only=True)

    class Meta:
        model = PerfilLogistica
        fields = [
            "id",
            "usuario",
            "username",
            "email",
            "rol",
            "rol_display",
            "sede",
            "sede_display",
            "numero_licencia",
            "disponible",
        ]


class VehiculoLogisticaSerializer(serializers.ModelSerializer):
    sede_display = serializers.CharField(source="get_sede_display", read_only=True)
    estado_disponibilidad_display = serializers.CharField(
        source="get_estado_disponibilidad_display",
        read_only=True,
    )

    class Meta:
        model = VehiculoLogistica
        fields = [
            "id",
            "codigo_interno",
            "caracteristicas",
            "capacidad_max_kg",
            "sede",
            "sede_display",
            "estado_disponibilidad",
            "estado_disponibilidad_display",
            "activo",
        ]

    def validate_capacidad_max_kg(self, value):
        if value <= Decimal("0.00"):
            raise serializers.ValidationError("La capacidad máxima de carga debe ser mayor a 0 kg.")
        return value


class RutaLogisticaSerializer(serializers.ModelSerializer):
    class Meta:
        model = RutaLogistica
        fields = [
            "id",
            "codigo",
            "origen",
            "destino",
            "distancia_km",
            "duracion_aprox_horas",
            "activa",
        ]

    def validate(self, attrs):
        distancia = attrs.get("distancia_km", getattr(self.instance, "distancia_km", None))
        duracion = attrs.get("duracion_aprox_horas", getattr(self.instance, "duracion_aprox_horas", None))
        if distancia is not None and distancia <= Decimal("0.00"):
            raise serializers.ValidationError({"distancia_km": "La distancia debe ser mayor a 0 km."})
        if duracion is not None and duracion <= Decimal("0.00"):
            raise serializers.ValidationError({"duracion_aprox_horas": "La duración debe ser mayor a 0 horas."})
        return attrs


class CargaLogisticaSerializer(serializers.ModelSerializer):
    estado_display = serializers.CharField(source="get_estado_display", read_only=True)

    class Meta:
        model = CargaLogistica
        fields = [
            "id",
            "codigo",
            "tipo_producto",
            "cantidad",
            "peso_kg",
            "cliente_destinatario",
            "condiciones_conservacion",
            "estado",
            "estado_display",
        ]

    def validate_peso_kg(self, value):
        if value <= Decimal("0.00"):
            raise serializers.ValidationError("El peso de la carga debe ser mayor a 0 kg.")
        return value

    def validate_cantidad(self, value):
        if value <= 0:
            raise serializers.ValidationError("La cantidad debe ser mayor a 0.")
        return value


class ViajeLogisticaSerializer(serializers.ModelSerializer):
    vehiculo_codigo = serializers.CharField(source="vehiculo.codigo_interno", read_only=True)
    conductor_username = serializers.CharField(source="conductor.username", read_only=True)
    ruta_codigo = serializers.CharField(source="ruta.codigo", read_only=True)
    estado_display = serializers.CharField(source="get_estado_display", read_only=True)
    peso_total_cargas_kg = serializers.SerializerMethodField()
    cargas_detalle = CargaLogisticaSerializer(source="cargas", many=True, read_only=True)

    class Meta:
        model = ViajeLogistica
        fields = [
            "id",
            "codigo",
            "vehiculo",
            "vehiculo_codigo",
            "conductor",
            "conductor_username",
            "ruta",
            "ruta_codigo",
            "cargas",
            "cargas_detalle",
            "peso_total_cargas_kg",
            "fecha_salida_programada",
            "fecha_llegada_estimada",
            "fecha_inicio_real",
            "fecha_fin_real",
            "estado",
            "estado_display",
            "observaciones",
            "creado_en",
            "actualizado_en",
        ]
        read_only_fields = [
            "estado",
            "fecha_inicio_real",
            "fecha_fin_real",
            "creado_en",
            "actualizado_en",
        ]

    def get_peso_total_cargas_kg(self, obj):
        return sum((c.peso_kg for c in obj.cargas.all()), Decimal("0.00"))

    def validate(self, attrs):
        instance = self.instance
        vehiculo = attrs.get("vehiculo", getattr(instance, "vehiculo", None))
        conductor = attrs.get("conductor", getattr(instance, "conductor", None))
        ruta = attrs.get("ruta", getattr(instance, "ruta", None))
        fecha_inicio = attrs.get(
            "fecha_salida_programada",
            getattr(instance, "fecha_salida_programada", None),
        )
        fecha_fin = attrs.get(
            "fecha_llegada_estimada",
            getattr(instance, "fecha_llegada_estimada", None),
        )
        cargas = attrs.get("cargas")

        if instance and instance.estado in [
            ViajeLogistica.EstadoViaje.FINALIZADO,
            ViajeLogistica.EstadoViaje.CANCELADO,
        ]:
            raise serializers.ValidationError(
                "RN-A06 / RN-A07: No se puede modificar un viaje finalizado o cancelado."
            )

        if ruta and not ruta.activa:
            raise serializers.ValidationError({"ruta": "La ruta seleccionada no se encuentra activa."})

        if conductor:
            perfil = getattr(conductor, "perfil_logistica", None)
            if perfil and perfil.rol != RolUsuarioLogistica.CONDUCTOR:
                raise serializers.ValidationError(
                    {"conductor": "El usuario asignado no tiene el rol de conductor."}
                )
            if perfil and not perfil.disponible and not instance:
                raise serializers.ValidationError(
                    {"conductor": "El conductor seleccionado no está disponible para operación."}
                )

        try:
            if vehiculo and not instance:
                ServicioLogisticaAnexoA.validar_vehiculo_disponible(vehiculo)

            if vehiculo and conductor and fecha_inicio and fecha_fin:
                ServicioLogisticaAnexoA.validar_sin_solapamiento(
                    vehiculo=vehiculo,
                    conductor=conductor,
                    fecha_inicio=fecha_inicio,
                    fecha_fin=fecha_fin,
                    viaje_id_excluir=instance.pk if instance else None,
                )

            cargas_a_evaluar = cargas if cargas is not None else (instance.cargas.all() if instance else [])
            if cargas is not None:
                for carga in cargas:
                    if carga.estado == CargaLogistica.EstadoCarga.ENTREGADA:
                        raise serializers.ValidationError(
                            f"RN-A09: La carga {carga.codigo} ya fue entregada y no puede reasignarse."
                        )
                    viajes_activos = carga.viajes.filter(
                        estado__in=[
                            ViajeLogistica.EstadoViaje.PROGRAMADO,
                            ViajeLogistica.EstadoViaje.EN_CURSO,
                        ]
                    )
                    if instance:
                        viajes_activos = viajes_activos.exclude(pk=instance.pk)
                    if viajes_activos.exists():
                        raise serializers.ValidationError(
                            f"RN-A04: La carga {carga.codigo} ya está asignada a otro viaje activo."
                        )

            if vehiculo:
                ServicioLogisticaAnexoA.validar_capacidad_cargas(vehiculo, cargas_a_evaluar)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages)

        return attrs


class CambioEstadoViajeSerializer(serializers.Serializer):
    estado = serializers.ChoiceField(choices=ViajeLogistica.EstadoViaje.choices)
    observaciones = serializers.CharField(required=False, allow_blank=True)

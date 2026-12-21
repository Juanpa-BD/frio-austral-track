from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Count, Q, Sum
from django.utils.dateparse import parse_date
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    CargaLogistica,
    PerfilLogistica,
    RolUsuarioLogistica,
    RutaLogistica,
    SedeOperativa,
    VehiculoLogistica,
    ViajeLogistica,
)
from .permissions import (
    EsAdministrador,
    EsAdminOEncargadoOperaciones,
    PermisoViajesAnexoA,
    obtener_rol_logistica,
)
from .serializers import (
    CambioEstadoViajeSerializer,
    CargaLogisticaSerializer,
    PerfilLogisticaSerializer,
    RutaLogisticaSerializer,
    VehiculoLogisticaSerializer,
    ViajeLogisticaSerializer,
)
from .services import ServicioLogisticaAnexoA


class PerfilLogisticaViewSet(viewsets.ModelViewSet):
    queryset = PerfilLogistica.objects.select_related("usuario").all()
    serializer_class = PerfilLogisticaSerializer
    permission_classes = [EsAdministrador]


class VehiculoLogisticaViewSet(viewsets.ModelViewSet):
    queryset = VehiculoLogistica.objects.all()
    serializer_class = VehiculoLogisticaSerializer
    permission_classes = [EsAdminOEncargadoOperaciones]

    def get_queryset(self):
        qs = super().get_queryset()
        sede = self.request.query_params.get("sede")
        estado = self.request.query_params.get("estado_disponibilidad")
        if sede:
            qs = qs.filter(sede=sede)
        if estado:
            qs = qs.filter(estado_disponibilidad=estado)
        return qs


class RutaLogisticaViewSet(viewsets.ModelViewSet):
    queryset = RutaLogistica.objects.all()
    serializer_class = RutaLogisticaSerializer
    permission_classes = [EsAdminOEncargadoOperaciones]


class CargaLogisticaViewSet(viewsets.ModelViewSet):
    queryset = CargaLogistica.objects.all()
    serializer_class = CargaLogisticaSerializer
    permission_classes = [EsAdminOEncargadoOperaciones]

    def destroy(self, request, *args, **kwargs):
        carga = self.get_object()
        if carga.estado != CargaLogistica.EstadoCarga.DISPONIBLE or carga.viajes.exists():
            return Response(
                {"detail": "RN-A09: No se puede eliminar una carga asignada, entregada o vinculada a viajes."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return super().destroy(request, *args, **kwargs)


class ViajeLogisticaViewSet(viewsets.ModelViewSet):
    serializer_class = ViajeLogisticaSerializer
    permission_classes = [PermisoViajesAnexoA]

    def get_queryset(self):
        qs = ViajeLogistica.objects.select_related("vehiculo", "conductor", "ruta").prefetch_related("cargas")
        rol = obtener_rol_logistica(self.request.user)
        if rol == RolUsuarioLogistica.CONDUCTOR:
            qs = qs.filter(conductor=self.request.user)

        fecha_desde = parse_date(self.request.query_params.get("fecha_desde", ""))
        fecha_hasta = parse_date(self.request.query_params.get("fecha_hasta", ""))
        vehiculo_id = self.request.query_params.get("vehiculo")
        conductor_id = self.request.query_params.get("conductor")
        sede = self.request.query_params.get("sede")
        estado = self.request.query_params.get("estado")

        if fecha_desde:
            qs = qs.filter(fecha_salida_programada__date__gte=fecha_desde)
        if fecha_hasta:
            qs = qs.filter(fecha_salida_programada__date__lte=fecha_hasta)
        if vehiculo_id:
            qs = qs.filter(vehiculo_id=vehiculo_id)
        if conductor_id:
            qs = qs.filter(conductor_id=conductor_id)
        if sede:
            qs = qs.filter(Q(vehiculo__sede=sede) | Q(conductor__perfil_logistica__sede=sede))
        if estado:
            qs = qs.filter(estado=estado)

        return qs.distinct()

    def perform_create(self, serializer):
        viaje = serializer.save()
        if viaje.cargas.exists():
            viaje.cargas.filter(estado=CargaLogistica.EstadoCarga.DISPONIBLE).update(
                estado=CargaLogistica.EstadoCarga.ASIGNADA
            )

    def perform_update(self, serializer):
        viaje = serializer.save()
        ServicioLogisticaAnexoA.validar_capacidad_cargas(viaje.vehiculo, viaje.cargas.all())
        if viaje.cargas.exists():
            viaje.cargas.filter(estado=CargaLogistica.EstadoCarga.DISPONIBLE).update(
                estado=CargaLogistica.EstadoCarga.ASIGNADA
            )

    def destroy(self, request, *args, **kwargs):
        return Response(
            {"detail": "RN-A07 / RN-A09: Los viajes no pueden eliminarse; utilice la cancelación si aún no inician."},
            status=status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    @action(detail=True, methods=["post"], url_path="cambiar-estado")
    def cambiar_estado(self, request, pk=None):
        viaje = self.get_object()
        serializer = CambioEstadoViajeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        nuevo_estado = serializer.validated_data["estado"]
        observaciones = serializer.validated_data.get("observaciones")

        try:
            if observaciones is not None and observaciones != "":
                viaje.observaciones = observaciones
            viaje_actualizado = ServicioLogisticaAnexoA.cambiar_estado_viaje(
                viaje=viaje,
                nuevo_estado=nuevo_estado,
                usuario_actor=request.user,
            )
        except DjangoValidationError as exc:
            return Response({"detail": exc.messages}, status=status.HTTP_400_BAD_REQUEST)

        return Response(ViajeLogisticaSerializer(viaje_actualizado).data, status=status.HTTP_200_OK)


class DashboardLogisticaView(APIView):
    permission_classes = [EsAdminOEncargadoOperaciones]

    def get(self, request):
        vehiculos_qs = VehiculoLogistica.objects.filter(activo=True)
        viajes_qs = ViajeLogistica.objects.all()

        por_sede = []
        for codigo_sede, nombre_sede in SedeOperativa.choices:
            v_sede = vehiculos_qs.filter(sede=codigo_sede)
            vj_sede = viajes_qs.filter(vehiculo__sede=codigo_sede)
            por_sede.append(
                {
                    "sede": codigo_sede,
                    "sede_nombre": nombre_sede,
                    "vehiculos_total": v_sede.count(),
                    "vehiculos_disponibles": v_sede.filter(
                        estado_disponibilidad=VehiculoLogistica.EstadoDisponibilidad.DISPONIBLE
                    ).count(),
                    "viajes_programados": vj_sede.filter(estado=ViajeLogistica.EstadoViaje.PROGRAMADO).count(),
                    "viajes_en_curso": vj_sede.filter(estado=ViajeLogistica.EstadoViaje.EN_CURSO).count(),
                    "viajes_finalizados": vj_sede.filter(estado=ViajeLogistica.EstadoViaje.FINALIZADO).count(),
                }
            )

        data = {
            "vehiculos": {
                "total_activos": vehiculos_qs.count(),
                "disponibles": vehiculos_qs.filter(
                    estado_disponibilidad=VehiculoLogistica.EstadoDisponibilidad.DISPONIBLE
                ).count(),
                "en_mantenimiento": vehiculos_qs.filter(
                    estado_disponibilidad=VehiculoLogistica.EstadoDisponibilidad.EN_MANTENIMIENTO
                ).count(),
                "fuera_de_servicio": vehiculos_qs.filter(
                    estado_disponibilidad=VehiculoLogistica.EstadoDisponibilidad.FUERA_DE_SERVICIO
                ).count(),
            },
            "viajes": {
                "programados": viajes_qs.filter(estado=ViajeLogistica.EstadoViaje.PROGRAMADO).count(),
                "en_curso": viajes_qs.filter(estado=ViajeLogistica.EstadoViaje.EN_CURSO).count(),
                "finalizados": viajes_qs.filter(estado=ViajeLogistica.EstadoViaje.FINALIZADO).count(),
                "cancelados": viajes_qs.filter(estado=ViajeLogistica.EstadoViaje.CANCELADO).count(),
            },
            "cargas": {
                "peso_total_registrado_kg": CargaLogistica.objects.aggregate(total=Sum("peso_kg"))["total"] or 0,
                "por_estado": list(
                    CargaLogistica.objects.values("estado").annotate(total=Count("id")).order_by("estado")
                ),
            },
            "distribucion_por_sede": por_sede,
        }
        return Response(data, status=status.HTTP_200_OK)

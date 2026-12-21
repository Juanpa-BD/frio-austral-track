from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class SedeOperativa(models.TextChoices):
    PUERTO_MONTT = "puerto_montt", "Puerto Montt"
    CASTRO = "castro", "Castro"
    PUNTA_ARENAS = "punta_arenas", "Punta Arenas"


class RolUsuarioLogistica(models.TextChoices):
    ADMINISTRADOR = "administrador", "Administrador"
    ENCARGADO_OPERACIONES = "encargado_operaciones", "Encargado de operaciones"
    CONDUCTOR = "conductor", "Conductor"


class PerfilLogistica(models.Model):
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="perfil_logistica",
        verbose_name="Usuario",
    )
    rol = models.CharField(
        max_length=30,
        choices=RolUsuarioLogistica.choices,
        default=RolUsuarioLogistica.CONDUCTOR,
        verbose_name="Rol",
    )
    sede = models.CharField(
        max_length=20,
        choices=SedeOperativa.choices,
        default=SedeOperativa.PUERTO_MONTT,
        verbose_name="Sede",
    )
    numero_licencia = models.CharField(
        max_length=30,
        blank=True,
        default="",
        verbose_name="Número de licencia de conducir",
    )
    disponible = models.BooleanField(
        default=True,
        verbose_name="Disponible para operación",
    )

    class Meta:
        verbose_name = "Perfil logístico"
        verbose_name_plural = "Perfiles logísticos"

    def __str__(self):
        return f"{self.usuario.username} ({self.get_rol_display()} - {self.get_sede_display()})"


class VehiculoLogistica(models.Model):
    class EstadoDisponibilidad(models.TextChoices):
        DISPONIBLE = "disponible", "Disponible"
        EN_MANTENIMIENTO = "en_mantenimiento", "En mantenimiento"
        FUERA_DE_SERVICIO = "fuera_de_servicio", "Fuera de servicio"

    codigo_interno = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="Identificación única / patente",
    )
    caracteristicas = models.CharField(
        max_length=160,
        verbose_name="Características del vehículo refrigerado",
    )
    capacidad_max_kg = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Capacidad máxima de carga (kg)",
    )
    sede = models.CharField(
        max_length=20,
        choices=SedeOperativa.choices,
        default=SedeOperativa.PUERTO_MONTT,
        verbose_name="Sede",
    )
    estado_disponibilidad = models.CharField(
        max_length=24,
        choices=EstadoDisponibilidad.choices,
        default=EstadoDisponibilidad.DISPONIBLE,
        verbose_name="Estado de disponibilidad",
    )
    activo = models.BooleanField(default=True, verbose_name="Activo")

    class Meta:
        ordering = ["codigo_interno"]
        verbose_name = "Vehículo refrigerado"
        verbose_name_plural = "Vehículos refrigerados"

    def __str__(self):
        return f"{self.codigo_interno} - {self.get_sede_display()} ({self.get_estado_disponibilidad_display()})"


class RutaLogistica(models.Model):
    codigo = models.CharField(max_length=24, unique=True, verbose_name="Código de ruta")
    origen = models.CharField(max_length=120, verbose_name="Origen")
    destino = models.CharField(max_length=120, verbose_name="Destino")
    distancia_km = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        verbose_name="Distancia estimada (km)",
    )
    duracion_aprox_horas = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        verbose_name="Duración aproximada (horas)",
    )
    activa = models.BooleanField(default=True, verbose_name="Ruta activa")

    class Meta:
        ordering = ["codigo"]
        verbose_name = "Ruta logística"
        verbose_name_plural = "Rutas logísticas"

    def __str__(self):
        return f"{self.codigo}: {self.origen} -> {self.destino}"


class CargaLogistica(models.Model):
    class EstadoCarga(models.TextChoices):
        DISPONIBLE = "disponible", "Disponible"
        ASIGNADA = "asignada", "Asignada a viaje"
        ENTREGADA = "entregada", "Entregada"

    codigo = models.CharField(max_length=24, unique=True, verbose_name="Código de carga")
    tipo_producto = models.CharField(max_length=120, verbose_name="Tipo de producto")
    cantidad = models.PositiveIntegerField(verbose_name="Cantidad (unidades/cajas)")
    peso_kg = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Peso total (kg)",
    )
    cliente_destinatario = models.CharField(
        max_length=150,
        verbose_name="Cliente destinatario",
    )
    condiciones_conservacion = models.CharField(
        max_length=120,
        default="-22 °C a -18 °C",
        verbose_name="Condiciones de conservación",
    )
    estado = models.CharField(
        max_length=20,
        choices=EstadoCarga.choices,
        default=EstadoCarga.DISPONIBLE,
        verbose_name="Estado de carga",
    )

    class Meta:
        ordering = ["codigo"]
        verbose_name = "Carga logística"
        verbose_name_plural = "Cargas logísticas"

    def __str__(self):
        return f"{self.codigo} - {self.tipo_producto} ({self.peso_kg} kg)"

    def delete(self, using=None, keep_parents=False):
        if self.estado != self.EstadoCarga.DISPONIBLE or self.viajes.exists():
            raise ValidationError(
                "RN-A09: No se puede eliminar una carga asignada, entregada o asociada a viajes."
            )
        return super().delete(using=using, keep_parents=keep_parents)


class ViajeLogistica(models.Model):
    class EstadoViaje(models.TextChoices):
        PROGRAMADO = "programado", "Programado"
        EN_CURSO = "en_curso", "En curso"
        FINALIZADO = "finalizado", "Finalizado"
        CANCELADO = "cancelado", "Cancelado"

    codigo = models.CharField(max_length=24, unique=True, verbose_name="Código de viaje")
    vehiculo = models.ForeignKey(
        VehiculoLogistica,
        on_delete=models.PROTECT,
        related_name="viajes",
        verbose_name="Vehículo",
    )
    conductor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="viajes_asignados",
        verbose_name="Conductor",
    )
    ruta = models.ForeignKey(
        RutaLogistica,
        on_delete=models.PROTECT,
        related_name="viajes",
        verbose_name="Ruta",
    )
    cargas = models.ManyToManyField(
        CargaLogistica,
        related_name="viajes",
        blank=True,
        verbose_name="Cargas asignadas",
    )
    fecha_salida_programada = models.DateTimeField(verbose_name="Fecha y hora de salida programada")
    fecha_llegada_estimada = models.DateTimeField(verbose_name="Fecha y hora de llegada estimada")
    fecha_inicio_real = models.DateTimeField(null=True, blank=True, verbose_name="Inicio real")
    fecha_fin_real = models.DateTimeField(null=True, blank=True, verbose_name="Fin real")
    estado = models.CharField(
        max_length=20,
        choices=EstadoViaje.choices,
        default=EstadoViaje.PROGRAMADO,
        verbose_name="Estado del viaje",
    )
    observaciones = models.TextField(blank=True, default="", verbose_name="Observaciones")
    creado_en = models.DateTimeField(auto_now_add=True, verbose_name="Creado en")
    actualizado_en = models.DateTimeField(auto_now=True, verbose_name="Actualizado en")

    class Meta:
        ordering = ["-fecha_salida_programada"]
        verbose_name = "Viaje logístico"
        verbose_name_plural = "Viajes logísticos"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(fecha_llegada_estimada__gt=models.F("fecha_salida_programada")),
                name="viaje_llegada_estimada_posterior_salida",
            )
        ]

    def __str__(self):
        return f"{self.codigo} ({self.get_estado_display()})"

    def clean(self):
        if (
            self.fecha_salida_programada
            and self.fecha_llegada_estimada
            and self.fecha_llegada_estimada <= self.fecha_salida_programada
        ):
            raise ValidationError(
                "La fecha y hora de llegada estimada debe ser posterior a la salida programada."
            )

        if self.pk and self.vehiculo_id:
            peso_total = sum((c.peso_kg for c in self.cargas.all()), Decimal("0.00"))
            if peso_total > self.vehiculo.capacidad_max_kg:
                raise ValidationError(
                    f"RN-A04: El peso total de las cargas ({peso_total} kg) supera la capacidad máxima del vehículo ({self.vehiculo.capacidad_max_kg} kg)."
                )

    def delete(self, using=None, keep_parents=False):
        raise ValidationError(
            "Los registros de viajes y operaciones históricas no pueden eliminarse por integridad y trazabilidad."
        )

from django.conf import settings
from django.db import models


class Camion(models.Model):
    class EstadoOperativo(models.TextChoices):
        EN_RUTA = "en_ruta", "En ruta"
        EN_BODEGA = "en_bodega", "En bodega"
        ENTREGADO = "entregado", "Entregado"
        ADVERTENCIA = "advertencia", "Advertencia"
        ALERTA_CRITICA = "alerta_critica", "Alerta crítica"
        AUXILIO_EN_CAMINO = "auxilio_en_camino", "Auxilio en camino"

    patente = models.CharField(max_length=12, unique=True, verbose_name="Patente")
    mac_sensor_iot = models.CharField(
        max_length=24,
        unique=True,
        verbose_name="MAC sensor IoT",
    )
    conductor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="camiones_asignados",
        verbose_name="Conductor asignado",
    )
    ubicacion_actual = models.CharField(
        max_length=140,
        default="Puerto Montt",
        verbose_name="Ubicación / tramo actual",
    )
    latitud = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        default=-41.469300,
        verbose_name="Latitud",
    )
    longitud = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        default=-72.942400,
        verbose_name="Longitud",
    )
    temperatura_actual = models.DecimalField(
        max_digits=5,
        decimal_places=1,
        default=-19.0,
        verbose_name="Temperatura actual (°C)",
    )
    estado_operativo = models.CharField(
        max_length=24,
        choices=EstadoOperativo.choices,
        default=EstadoOperativo.EN_RUTA,
        verbose_name="Estado operativo",
    )
    minutos_fuera_rango = models.PositiveIntegerField(
        default=0,
        verbose_name="Minutos acumulados fuera de rango",
    )
    ultima_sincronizacion = models.DateTimeField(
        auto_now=True,
        verbose_name="Última sincronización",
    )
    activo = models.BooleanField(default=True, verbose_name="Unidad activa")

    class Meta:
        ordering = ["patente"]
        verbose_name = "Camión refrigerado"
        verbose_name_plural = "Camiones refrigerados"
        indexes = [
            models.Index(fields=["estado_operativo", "activo"]),
        ]

    def __str__(self):
        return f"{self.patente} ({self.get_estado_operativo_display()})"


class RegistroTemperaturaIoT(models.Model):
    class NivelEstado(models.TextChoices):
        OPTIMA = "optima", "Óptima"
        PREALERTA = "prealerta", "Prealerta"
        ALERTA_CRITICA = "alerta_critica", "Alerta crítica"
        CADENA_ROTA = "cadena_rota", "Cadena de frío rota"

    camion = models.ForeignKey(
        Camion,
        on_delete=models.PROTECT,
        related_name="lecturas_iot",
        verbose_name="Camión",
    )
    temperatura = models.DecimalField(max_digits=5, decimal_places=1, verbose_name="Temperatura (°C)")
    nivel_estado = models.CharField(
        max_length=20,
        choices=NivelEstado.choices,
        default=NivelEstado.OPTIMA,
        verbose_name="Nivel térmico",
    )
    minutos_acumulados = models.PositiveIntegerField(
        default=0,
        verbose_name="Minutos acumulados fuera de umbral",
    )
    origen_offline = models.BooleanField(
        default=False,
        verbose_name="Sincronizado desde caché offline",
    )
    registrado_en = models.DateTimeField(auto_now_add=True, verbose_name="Registrado en")

    class Meta:
        ordering = ["-registrado_en"]
        verbose_name = "Registro de temperatura IoT"
        verbose_name_plural = "Registros de temperatura IoT"
        indexes = [
            models.Index(fields=["camion", "-registrado_en"]),
            models.Index(fields=["nivel_estado"]),
        ]

    def __str__(self):
        return f"{self.camion.patente}: {self.temperatura} °C [{self.get_nivel_estado_display()}]"
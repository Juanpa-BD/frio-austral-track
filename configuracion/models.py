from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class ReglaTermica(models.Model):
    nombre_perfil = models.CharField(
        max_length=120,
        unique=True,
        verbose_name="Perfil térmico",
    )
    temp_optima_min = models.DecimalField(
        max_digits=5,
        decimal_places=1,
        default=-22.0,
        verbose_name="Temperatura óptima mínima (°C)",
    )
    temp_optima_max = models.DecimalField(
        max_digits=5,
        decimal_places=1,
        default=-18.0,
        verbose_name="Temperatura óptima máxima (°C)",
    )
    temp_prealerta = models.DecimalField(
        max_digits=5,
        decimal_places=1,
        default=-15.0,
        verbose_name="Umbral de prealerta (°C)",
    )
    temp_critica = models.DecimalField(
        max_digits=5,
        decimal_places=1,
        default=-12.0,
        verbose_name="Umbral crítico (°C)",
    )
    tiempo_tolerancia_min = models.PositiveIntegerField(
        default=15,
        verbose_name="Ventana de auxilio / tolerancia (minutos)",
        help_text="Minutos de margen para socorrer o estabilizar la carga antes de marcar cadena rota.",
    )
    notificar_gerencia = models.BooleanField(default=True, verbose_name="Notificar a Gerencia")
    notificar_administrador = models.BooleanField(default=True, verbose_name="Notificar a Administrador")
    notificar_cliente = models.BooleanField(default=False, verbose_name="Avisar al cliente por correo")
    activa = models.BooleanField(default=True, verbose_name="Regla activa")
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-activa", "nombre_perfil"]
        verbose_name = "Regla térmica"
        verbose_name_plural = "Reglas térmicas"

    def __str__(self):
        return f"{self.nombre_perfil} (Prealerta {self.temp_prealerta} °C / Crítica {self.temp_critica} °C)"

    def clean(self):
        if self.temp_optima_min >= self.temp_optima_max:
            raise ValidationError("La temperatura óptima mínima debe ser menor que la máxima.")
        if self.temp_optima_max > self.temp_prealerta:
            raise ValidationError("La temperatura óptima máxima no puede superar el umbral de prealerta.")
        if self.temp_prealerta >= self.temp_critica:
            raise ValidationError("El umbral de prealerta debe ser más frío (menor) que el umbral crítico.")
        if self.tiempo_tolerancia_min < 1:
            raise ValidationError("La ventana de tolerancia debe ser de al menos 1 minuto.")

    @classmethod
    def obtener_activa(cls):
        regla = cls.objects.filter(activa=True).first()
        if regla:
            return regla
        defaults = getattr(settings, "TERMICOS_DEFAULT", {})
        return cls(
            nombre_perfil="Congelados - Región de Los Lagos",
            temp_optima_min=defaults.get("temp_optima_min", -22.0),
            temp_optima_max=defaults.get("temp_optima_max", -18.0),
            temp_prealerta=defaults.get("temp_prealerta", -15.0),
            temp_critica=defaults.get("temp_critica", -12.0),
            tiempo_tolerancia_min=defaults.get("tiempo_tolerancia_min", 15),
            activa=True,
        )
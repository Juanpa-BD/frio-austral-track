from decimal import Decimal
from django.conf import settings
from django.db import models

from flota.models import Camion


class ProductoRefrigerado(models.Model):
    nombre = models.CharField(max_length=120, unique=True, verbose_name="Producto")
    formato = models.CharField(max_length=80, verbose_name="Formato / envase")
    categoria = models.CharField(max_length=80, default="Congelados", verbose_name="Categoría")
    precio_neto_clp = models.PositiveIntegerField(verbose_name="Precio neto (CLP)")
    stock_cajas = models.PositiveIntegerField(default=0, verbose_name="Stock disponible (cajas)")
    activo = models.BooleanField(default=True, verbose_name="Disponible en catálogo")

    class Meta:
        ordering = ["nombre"]
        verbose_name = "Producto refrigerado"
        verbose_name_plural = "Productos refrigerados"

    def __str__(self):
        return f"{self.nombre} ({self.formato})"


class Despacho(models.Model):
    class Prioridad(models.TextChoices):
        URGENTE = "urgente", "Urgente"
        ALTA = "alta", "Alta"
        NORMAL = "normal", "Normal"

    class EstadoDespacho(models.TextChoices):
        EN_RUTA = "en_ruta", "En ruta"
        EN_BODEGA = "en_bodega", "En bodega"
        ENTREGADO = "entregado", "Entregado"
        RECHAZADO = "rechazado", "Rechazado"

    class EstadoPago(models.TextChoices):
        PAGADO = "pagado", "Pagado"
        PENDIENTE = "pendiente", "Pendiente"

    codigo = models.CharField(max_length=24, unique=True, verbose_name="Código de despacho")
    cliente = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="despachos_cliente",
        verbose_name="Cliente",
    )
    camion = models.ForeignKey(
        Camion,
        on_delete=models.PROTECT,
        related_name="despachos",
        verbose_name="Camión asignado",
    )
    prioridad = models.CharField(
        max_length=16,
        choices=Prioridad.choices,
        default=Prioridad.NORMAL,
        verbose_name="Prioridad",
    )
    direccion_entrega = models.CharField(max_length=200, verbose_name="Dirección de entrega")
    comuna = models.CharField(max_length=80, verbose_name="Comuna")
    estado_despacho = models.CharField(
        max_length=20,
        choices=EstadoDespacho.choices,
        default=EstadoDespacho.EN_BODEGA,
        verbose_name="Estado de despacho",
    )
    estado_pago = models.CharField(
        max_length=16,
        choices=EstadoPago.choices,
        default=EstadoPago.PENDIENTE,
        verbose_name="Estado de pago",
    )
    foto_entrega = models.ImageField(
        upload_to="entregas/%Y/%m/",
        blank=True,
        null=True,
        verbose_name="Fotografía de entrega / guía",
    )
    observaciones_entrega = models.CharField(
        max_length=300,
        blank=True,
        default="",
        verbose_name="Observaciones de entrega",
    )
    motivo_rechazo = models.TextField(blank=True, default="", verbose_name="Motivo de rechazo")
    subtotal_clp = models.PositiveIntegerField(default=0, verbose_name="Subtotal neto (CLP)")
    costo_despacho_clp = models.PositiveIntegerField(default=13000, verbose_name="Despacho refrigerado (CLP)")
    iva_clp = models.PositiveIntegerField(default=0, verbose_name="IVA 19% (CLP)")
    total_clp = models.PositiveIntegerField(default=0, verbose_name="Total a pagar (CLP)")
    creado_en = models.DateTimeField(auto_now_add=True, verbose_name="Creado en")
    actualizado_en = models.DateTimeField(auto_now=True, verbose_name="Actualizado en")

    class Meta:
        ordering = ["-creado_en"]
        verbose_name = "Despacho"
        verbose_name_plural = "Despachos"
        indexes = [
            models.Index(fields=["estado_despacho", "prioridad"]),
            models.Index(fields=["cliente", "-creado_en"]),
        ]

    def __str__(self):
        return f"{self.codigo} - {self.comuna} ({self.get_estado_despacho_display()})"

    def recalcular_totales(self):
        subtotal = sum(item.subtotal_linea_clp for item in self.items.all())
        iva = int(round((subtotal + self.costo_despacho_clp) * Decimal("0.19")))
        self.subtotal_clp = subtotal
        self.iva_clp = iva
        self.total_clp = subtotal + self.costo_despacho_clp + iva
        self.save(update_fields=["subtotal_clp", "iva_clp", "total_clp", "actualizado_en"])


class ItemDespacho(models.Model):
    despacho = models.ForeignKey(
        Despacho,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="Despacho",
    )
    producto = models.ForeignKey(
        ProductoRefrigerado,
        on_delete=models.PROTECT,
        related_name="items_despacho",
        verbose_name="Producto",
    )
    cantidad_cajas = models.PositiveIntegerField(default=1, verbose_name="Cantidad (cajas)")
    precio_unitario_clp = models.PositiveIntegerField(verbose_name="Precio unitario neto (CLP)")

    class Meta:
        verbose_name = "Ítem de despacho"
        verbose_name_plural = "Ítems de despacho"

    def __str__(self):
        return f"{self.cantidad_cajas} x {self.producto.nombre}"

    @property
    def subtotal_linea_clp(self):
        return self.cantidad_cajas * self.precio_unitario_clp
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from .models import (
    CargaLogistica,
    PerfilLogistica,
    RolUsuarioLogistica,
    RutaLogistica,
    SedeOperativa,
    VehiculoLogistica,
    ViajeLogistica,
)
from .services import ServicioLogisticaAnexoA

User = get_user_model()


class LogisticaAnexoATests(TestCase):
    def setUp(self):
        self.conductor = User.objects.create_user(
            username="cond_test", password="Password123!"
        )
        PerfilLogistica.objects.create(
            usuario=self.conductor,
            rol=RolUsuarioLogistica.CONDUCTOR,
            sede=SedeOperativa.PUERTO_MONTT,
            numero_licencia="A4-12345",
            disponible=True,
        )
        self.vehiculo = VehiculoLogistica.objects.create(
            codigo_interno="VH-01",
            caracteristicas="Camión frigorífico -20 °C",
            capacidad_max_kg=Decimal("1000.00"),
            sede=SedeOperativa.PUERTO_MONTT,
            estado_disponibilidad=VehiculoLogistica.EstadoDisponibilidad.DISPONIBLE,
        )
        self.ruta = RutaLogistica.objects.create(
            codigo="RT-01",
            origen="Puerto Montt",
            destino="Castro",
            distancia_km=Decimal("180.00"),
            duracion_aprox_horas=Decimal("4.50"),
            activa=True,
        )
        self.carga = CargaLogistica.objects.create(
            codigo="CG-01",
            tipo_producto="Salmón congelado",
            cantidad=20,
            peso_kg=Decimal("600.00"),
            cliente_destinatario="Hotel del Sur",
        )

    def test_no_permite_exceder_capacidad_vehiculo(self):
        carga_pesada = CargaLogistica.objects.create(
            codigo="CG-02",
            tipo_producto="Centolla congelada",
            cantidad=15,
            peso_kg=Decimal("500.00"),
            cliente_destinatario="Supermercado Suramar",
        )
        with self.assertRaises(ValidationError):
            ServicioLogisticaAnexoA.validar_capacidad_cargas(
                self.vehiculo, [self.carga, carga_pesada]
            )

    def test_no_permite_eliminar_viaje_historico(self):
        inicio = timezone.now() + timezone.timedelta(hours=1)
        fin = inicio + timezone.timedelta(hours=4)
        viaje = ViajeLogistica.objects.create(
            codigo="VJ-01",
            vehiculo=self.vehiculo,
            conductor=self.conductor,
            ruta=self.ruta,
            fecha_salida_programada=inicio,
            fecha_llegada_estimada=fin,
        )
        viaje.cargas.add(self.carga)
        with self.assertRaises(ValidationError):
            viaje.delete()

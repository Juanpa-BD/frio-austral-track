import tempfile
from decimal import Decimal
from django.contrib.auth.models import Group, User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from PIL import Image as PilImage
import io

from configuracion.models import ReglaTermica
from despachos.models import Despacho
from flota.models import Camion, RegistroTemperaturaIoT
from flota.servicios import registrar_telemetria_camion


def generar_imagen_test(nombre="evidencia.png", formato="PNG", tamano=(10, 10), color=(0, 120, 215)):
    buffer = io.BytesIO()
    imagen = PilImage.new("RGB", tamano, color=color)
    imagen.save(buffer, format=formato)
    buffer.seek(0)
    return SimpleUploadedFile(nombre, buffer.read(), content_type=f"image/{formato.lower()}")


class FlotaYDespachosPruebasTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.grupo_conductor, _ = Group.objects.get_or_create(name="Conductor")
        self.grupo_cliente, _ = Group.objects.get_or_create(name="Cliente")

        self.conductor = User.objects.create_user(username="conductor1", password="PasswordSegura123!")
        self.conductor.groups.add(self.grupo_conductor)

        self.otro_conductor = User.objects.create_user(username="conductor2", password="PasswordSegura123!")
        self.otro_conductor.groups.add(self.grupo_conductor)

        self.cliente_user = User.objects.create_user(username="cliente1", password="PasswordSegura123!")
        self.cliente_user.groups.add(self.grupo_cliente)

        ReglaTermica.objects.get_or_create(
            defaults={
                "temp_optima_min": Decimal("-22.0"),
                "temp_optima_max": Decimal("-18.0"),
                "temp_prealerta": Decimal("-15.0"),
                "temp_critica": Decimal("-12.0"),
                "tiempo_tolerancia_min": 15,
            }
        )

        self.camion = Camion.objects.create(
            patente="FA-TR01",
            mac_sensor_iot="AA:BB:CC:DD:EE:01",
            conductor=self.conductor,
            temperatura_actual=Decimal("-19.5"),
            estado_operativo=Camion.EstadoOperativo.EN_RUTA,
        )

        self.despacho = Despacho.objects.create(
            codigo="DSP-001",
            cliente=self.cliente_user,
            camion=self.camion,
            direccion_entrega="Av. Costanera 123",
            comuna="Puerto Montt",
            estado_despacho=Despacho.EstadoDespacho.EN_RUTA,
            costo_despacho_clp=25000,
        )

    def test_telemetria_offline_actualiza_estado_y_origen(self):
        lectura, evaluacion = registrar_telemetria_camion(
            camion=self.camion,
            temperatura=Decimal("-10.5"),
            minutos_transcurridos_lectura=16,
            origen_offline=True,
        )
        self.camion.refresh_from_db()
        self.assertTrue(lectura.origen_offline)
        self.assertEqual(lectura.nivel_estado, RegistroTemperaturaIoT.NivelEstado.CADENA_ROTA)
        self.assertEqual(self.camion.estado_operativo, Camion.EstadoOperativo.ALERTA_CRITICA)
        self.assertEqual(evaluacion["minutos_acumulados"], 16)

    def test_conductor_no_puede_registrar_lectura_en_camion_ajeno(self):
        self.client.login(username="conductor2", password="PasswordSegura123!")
        url = reverse("flota:camion_lectura", args=[self.camion.pk])
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 404)

    @override_settings(MEDIA_ROOT=tempfile.gettempdir())
    def test_confirmar_entrega_con_fotografia_valida(self):
        self.client.login(username="conductor1", password="PasswordSegura123!")
        url = reverse("despachos:confirmar_entrega", args=[self.despacho.pk])
        imagen = generar_imagen_test("guia_entrega.png", "PNG")
        resp = self.client.post(
            url,
            {
                "foto_entrega": imagen,
                "observaciones_entrega": "Recepción conforme en cámara de frío.",
            },
        )
        self.assertRedirects(resp, reverse("despachos:lista"))
        self.despacho.refresh_from_db()
        self.assertEqual(self.despacho.estado_despacho, Despacho.EstadoDespacho.ENTREGADO)
        self.assertTrue(bool(self.despacho.foto_entrega))
        self.assertEqual(self.despacho.observaciones_entrega, "Recepción conforme en cámara de frío.")

    @override_settings(MEDIA_ROOT=tempfile.gettempdir())
    def test_rechaza_archivo_no_imagen_en_entrega(self):
        self.client.login(username="conductor1", password="PasswordSegura123!")
        url = reverse("despachos:confirmar_entrega", args=[self.despacho.pk])
        archivo_texto = SimpleUploadedFile("virus.txt", b"no es imagen", content_type="text/plain")
        resp = self.client.post(url, {"foto_entrega": archivo_texto})
        self.assertEqual(resp.status_code, 200)
        self.despacho.refresh_from_db()
        self.assertEqual(self.despacho.estado_despacho, Despacho.EstadoDespacho.EN_RUTA)
from decimal import Decimal
from django.utils import timezone

from configuracion.models import ReglaTermica
from .models import Camion, RegistroTemperaturaIoT


def evaluar_lectura_termica(
    temperatura,
    minutos_previos=0,
    minutos_transcurridos_lectura=1,
    regla=None,
):
    """Evalúa una lectura térmica usando la regla activa y la ventana de auxilio."""
    regla = regla or ReglaTermica.obtener_activa()
    temp = Decimal(str(temperatura))
    prealerta = Decimal(str(regla.temp_prealerta))
    critica = Decimal(str(regla.temp_critica))
    tolerancia = int(regla.tiempo_tolerancia_min)
    incremento = max(int(minutos_transcurridos_lectura), 0)

    if temp > critica:
        minutos_acumulados = int(minutos_previos) + incremento
        nivel = (
            RegistroTemperaturaIoT.NivelEstado.CADENA_ROTA
            if minutos_acumulados >= tolerancia
            else RegistroTemperaturaIoT.NivelEstado.ALERTA_CRITICA
        )
        requiere_auxilio = True
    elif temp > prealerta:
        minutos_acumulados = int(minutos_previos) + incremento
        nivel = (
            RegistroTemperaturaIoT.NivelEstado.CADENA_ROTA
            if minutos_acumulados >= tolerancia
            else RegistroTemperaturaIoT.NivelEstado.PREALERTA
        )
        requiere_auxilio = minutos_acumulados >= tolerancia
    else:
        minutos_acumulados = 0
        nivel = RegistroTemperaturaIoT.NivelEstado.OPTIMA
        requiere_auxilio = False

    minutos_restantes_auxilio = max(tolerancia - minutos_acumulados, 0)
    return {
        "nivel_estado": nivel,
        "minutos_acumulados": minutos_acumulados,
        "minutos_restantes_auxilio": minutos_restantes_auxilio,
        "requiere_auxilio": requiere_auxilio,
    }


def registrar_telemetria_camion(
    camion,
    temperatura,
    minutos_transcurridos_lectura=1,
    origen_offline=False,
    regla=None,
):
    """Registra una lectura IoT y actualiza el estado térmico y operativo del camión."""
    regla = regla or ReglaTermica.obtener_activa()
    minutos_previos = camion.minutos_fuera_rango if camion.minutos_fuera_rango else 0
    evaluacion = evaluar_lectura_termica(
        temperatura=temperatura,
        minutos_previos=minutos_previos,
        minutos_transcurridos_lectura=minutos_transcurridos_lectura,
        regla=regla,
    )

    lectura = RegistroTemperaturaIoT.objects.create(
        camion=camion,
        temperatura=Decimal(str(temperatura)),
        nivel_estado=evaluacion["nivel_estado"],
        minutos_acumulados=evaluacion["minutos_acumulados"],
        origen_offline=origen_offline,
    )

    camion.temperatura_actual = Decimal(str(temperatura))
    camion.minutos_fuera_rango = evaluacion["minutos_acumulados"]
    camion.ultima_sincronizacion = timezone.now()

    if camion.estado_operativo != Camion.EstadoOperativo.AUXILIO_EN_CAMINO:
        if evaluacion["nivel_estado"] in (
            RegistroTemperaturaIoT.NivelEstado.ALERTA_CRITICA,
            RegistroTemperaturaIoT.NivelEstado.CADENA_ROTA,
        ):
            camion.estado_operativo = Camion.EstadoOperativo.ALERTA_CRITICA
        elif evaluacion["nivel_estado"] == RegistroTemperaturaIoT.NivelEstado.PREALERTA:
            camion.estado_operativo = Camion.EstadoOperativo.ADVERTENCIA
        elif camion.estado_operativo in (
            Camion.EstadoOperativo.ALERTA_CRITICA,
            Camion.EstadoOperativo.ADVERTENCIA,
        ):
            camion.estado_operativo = Camion.EstadoOperativo.EN_RUTA

    camion.save()
    return lectura, evaluacion
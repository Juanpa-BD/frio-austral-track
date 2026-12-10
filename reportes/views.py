from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.generic import TemplateView

from despachos.models import Despacho
from flota.models import RegistroTemperaturaIoT
from paginas.permisos import es_admin, es_cliente, es_conductor, es_gerencia


class CentroReportesView(LoginRequiredMixin, TemplateView):
    template_name = "reportes/reportes_centro.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        lecturas_qs = RegistroTemperaturaIoT.objects.select_related("camion", "camion__conductor")[:20]
        despachos_qs = Despacho.objects.select_related("cliente", "camion")

        if es_cliente(user) and not (es_admin(user) or es_gerencia(user)):
            despachos_qs = despachos_qs.filter(cliente=user)
            camiones_ids = list(despachos_qs.values_list("camion_id", flat=True).distinct())
            lecturas_qs = RegistroTemperaturaIoT.objects.select_related("camion").filter(camion_id__in=camiones_ids)[:20]
        elif es_conductor(user) and not (es_admin(user) or es_gerencia(user)):
            despachos_qs = despachos_qs.filter(camion__conductor=user)
            lecturas_qs = RegistroTemperaturaIoT.objects.select_related("camion").filter(camion__conductor=user)[:20]

        lecturas_lista = list(reversed(list(lecturas_qs)))
        serie_temperaturas = [float(l.temperatura) for l in lecturas_lista]
        serie_etiquetas = [
            f"{l.camion.patente} ({timezone.localtime(l.registrado_en).strftime('%H:%M')})"
            for l in lecturas_lista
        ]
        total_lecturas = len(lecturas_lista)
        lecturas_ok = sum(
            1 for l in lecturas_lista if l.nivel_estado == RegistroTemperaturaIoT.NivelEstado.OPTIMA
        )
        cumplimiento_pct = round((lecturas_ok / total_lecturas) * 100, 1) if total_lecturas else 100.0

        context.update(
            {
                "lecturas": lecturas_lista,
                "despachos": despachos_qs[:15],
                "serie_temperaturas": serie_temperaturas,
                "serie_etiquetas": serie_etiquetas,
                "cumplimiento_pct": cumplimiento_pct,
                "total_lecturas": total_lecturas,
            }
        )
        return context


class CertificadoCadenaFrioView(LoginRequiredMixin, TemplateView):
    template_name = "reportes/certificado_cadena_frio.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        qs = Despacho.objects.select_related("cliente", "camion", "camion__conductor").prefetch_related(
            "items__producto",
            "camion__lecturas_iot",
        )
        user = self.request.user
        if es_cliente(user) and not (es_admin(user) or es_gerencia(user)):
            qs = qs.filter(cliente=user)
        elif es_conductor(user) and not (es_admin(user) or es_gerencia(user)):
            qs = qs.filter(camion__conductor=user)

        despacho = get_object_or_404(qs, pk=self.kwargs["pk"])
        lecturas = list(despacho.camion.lecturas_iot.all()[:25])
        cadena_intacta = all(
            l.nivel_estado != RegistroTemperaturaIoT.NivelEstado.CADENA_ROTA for l in lecturas
        )
        context.update(
            {
                "despacho": despacho,
                "items": despacho.items.all(),
                "lecturas": lecturas,
                "cadena_intacta": cadena_intacta,
                "emitido_en": timezone.now(),
            }
        )
        return context
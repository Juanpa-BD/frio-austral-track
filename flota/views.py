from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, ListView, TemplateView, UpdateView

from configuracion.models import ReglaTermica
from paginas.permisos import (
    ROL_ADMINISTRADOR,
    ROL_CONDUCTOR,
    ROL_GERENCIA,
    RolRequeridoMixin,
    es_admin,
    es_conductor,
    es_gerencia,
)
from .forms import CamionForm, LecturaTermicaForm
from .models import Camion, RegistroTemperaturaIoT
from .servicios import registrar_telemetria_camion


class DashboardOperativoView(LoginRequiredMixin, TemplateView):
    template_name = "flota/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        camiones_qs = Camion.objects.select_related("conductor").filter(activo=True)
        if es_conductor(user) and not (es_admin(user) or es_gerencia(user)):
            camiones_qs = camiones_qs.filter(conductor=user)

        camiones = list(camiones_qs)
        camiones_mapa = [
            {
                "patente": c.patente,
                "ubicacion": c.ubicacion_actual,
                "temperatura": str(c.temperatura_actual),
                "estado": c.get_estado_operativo_display(),
                "lat": float(c.latitud),
                "lon": float(c.longitud),
            }
            for c in camiones
        ]
        lecturas_recientes = list(
            RegistroTemperaturaIoT.objects.select_related("camion", "camion__conductor")[:8]
        )
        if es_conductor(user) and not (es_admin(user) or es_gerencia(user)):
            lecturas_recientes = [l for l in lecturas_recientes if l.camion.conductor_id == user.id]

        regla = ReglaTermica.obtener_activa()
        alertas = [
            c for c in camiones
            if c.estado_operativo in (
                Camion.EstadoOperativo.ALERTA_CRITICA,
                Camion.EstadoOperativo.ADVERTENCIA,
                Camion.EstadoOperativo.AUXILIO_EN_CAMINO,
            )
        ]

        context.update(
            {
                "camiones": camiones,
                "camiones_mapa": camiones_mapa,
                "total_camiones": len(camiones),
                "en_ruta_count": sum(1 for c in camiones if c.estado_operativo == Camion.EstadoOperativo.EN_RUTA),
                "alertas_count": len(alertas),
                "alertas": alertas,
                "lecturas_recientes": lecturas_recientes,
                "regla_activa": regla,
                "puede_gestionar_flota": es_admin(user),
                "puede_despachar_auxilio": es_admin(user) or es_gerencia(user),
            }
        )
        return context


class CamionListView(LoginRequiredMixin, ListView):
    model = Camion
    template_name = "flota/camion_list.html"
    context_object_name = "camiones"
    paginate_by = 8

    def get_queryset(self):
        qs = Camion.objects.select_related("conductor")
        user = self.request.user
        if es_conductor(user) and not (es_admin(user) or es_gerencia(user)):
            qs = qs.filter(conductor=user)
        estado = (self.request.GET.get("estado") or "").strip()
        if estado:
            qs = qs.filter(estado_operativo=estado)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["puede_crear"] = es_admin(self.request.user)
        context["puede_editar"] = es_admin(self.request.user)
        context["puede_eliminar"] = es_admin(self.request.user)
        context["puede_registrar_lectura"] = es_admin(self.request.user) or es_conductor(self.request.user)
        context["puede_auxilio"] = es_admin(self.request.user) or es_gerencia(self.request.user)
        context["estado_filtro"] = self.request.GET.get("estado", "")
        return context


class CamionCreateView(RolRequeridoMixin, CreateView):
    model = Camion
    form_class = CamionForm
    roles_permitidos = (ROL_ADMINISTRADOR,)
    template_name = "compartidos/formulario.html"
    success_url = reverse_lazy("flota:camion_lista")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["titulo_form"] = "Registrar camión refrigerado"
        context["url_volver"] = reverse_lazy("flota:camion_lista")
        return context

    def form_valid(self, form):
        messages.success(self.request, f"Camión {form.instance.patente} registrado.")
        return super().form_valid(form)


class CamionUpdateView(RolRequeridoMixin, UpdateView):
    model = Camion
    form_class = CamionForm
    roles_permitidos = (ROL_ADMINISTRADOR,)
    template_name = "compartidos/formulario.html"
    success_url = reverse_lazy("flota:camion_lista")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["titulo_form"] = f"Editar camión {self.object.patente}"
        context["url_volver"] = reverse_lazy("flota:camion_lista")
        return context

    def form_valid(self, form):
        messages.success(self.request, f"Camión {form.instance.patente} actualizado.")
        return super().form_valid(form)


class CamionDeleteView(RolRequeridoMixin, DeleteView):
    model = Camion
    roles_permitidos = (ROL_ADMINISTRADOR,)
    template_name = "compartidos/confirmar_eliminar.html"
    success_url = reverse_lazy("flota:camion_lista")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["titulo_eliminar"] = f"Eliminar camión {self.object.patente}"
        context["descripcion_objeto"] = f"Unidad {self.object.patente} (Sensor {self.object.mac_sensor_iot})"
        context["url_cancelar"] = reverse_lazy("flota:camion_lista")
        return context

    def form_valid(self, form):
        patente = self.object.patente
        try:
            response = super().form_valid(form)
            messages.success(self.request, f"Camión {patente} eliminado.")
            return response
        except ProtectedError:
            messages.error(
                self.request,
                f"No se puede eliminar {patente} porque tiene lecturas IoT o despachos asociados.",
            )
            return redirect("flota:camion_lista")


class RegistrarLecturaTermicaView(LoginRequiredMixin, View):
    def get(self, request, pk):
        camion = self._obtener_camion_autorizado(request, pk)
        form = LecturaTermicaForm(initial={"temperatura": camion.temperatura_actual})
        return self._render_form(request, camion, form)

    def post(self, request, pk):
        camion = self._obtener_camion_autorizado(request, pk)
        form = LecturaTermicaForm(request.POST)
        if not form.is_valid():
            return self._render_form(request, camion, form)

        lectura, evaluacion = registrar_telemetria_camion(
            camion=camion,
            temperatura=form.cleaned_data["temperatura"],
            minutos_transcurridos_lectura=form.cleaned_data["minutos_transcurridos"],
            origen_offline=form.cleaned_data["origen_offline"],
        )
        messages.success(
            request,
            f"Lectura {lectura.temperatura} °C registrada en {camion.patente} -> "
            f"{lectura.get_nivel_estado_display()} (Margen restante auxilio: {evaluacion['minutos_restantes_auxilio']} min).",
        )
        return redirect("flota:camion_lista")

    def _obtener_camion_autorizado(self, request, pk):
        qs = Camion.objects.select_related("conductor")
        if es_conductor(request.user) and not (es_admin(request.user) or es_gerencia(request.user)):
            qs = qs.filter(conductor=request.user)
        return get_object_or_404(qs, pk=pk)

    def _render_form(self, request, camion, form):
        from django.shortcuts import render

        return render(
            request,
            "compartidos/formulario.html",
            {
                "form": form,
                "titulo_form": f"Registrar lectura térmica — {camion.patente}",
                "url_volver": reverse_lazy("flota:camion_lista"),
            },
        )


class DespacharAuxilioRutaView(RolRequeridoMixin, View):
    roles_permitidos = (ROL_ADMINISTRADOR, ROL_GERENCIA)
    http_method_names = ["post"]

    def post(self, request, pk):
        camion = get_object_or_404(Camion, pk=pk)
        camion.estado_operativo = Camion.EstadoOperativo.AUXILIO_EN_CAMINO
        camion.save(update_fields=["estado_operativo", "ultima_sincronizacion"])
        messages.warning(
            request,
            f"Unidad de auxilio en camino hacia {camion.patente} ({camion.ubicacion_actual}) para proteger la cadena de frío.",
        )
        return redirect(request.POST.get("next") or "flota:camion_lista")
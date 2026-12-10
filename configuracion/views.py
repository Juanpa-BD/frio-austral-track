from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView, UpdateView

from paginas.permisos import ROL_ADMINISTRADOR, RolRequeridoMixin
from .forms import ReglaTermicaForm
from .models import ReglaTermica


class ReglaTermicaListView(RolRequeridoMixin, ListView):
    model = ReglaTermica
    roles_permitidos = (ROL_ADMINISTRADOR,)
    template_name = "configuracion/regla_list.html"
    context_object_name = "reglas"


class ReglaTermicaCreateView(RolRequeridoMixin, CreateView):
    model = ReglaTermica
    form_class = ReglaTermicaForm
    roles_permitidos = (ROL_ADMINISTRADOR,)
    template_name = "compartidos/formulario.html"
    success_url = reverse_lazy("configuracion:regla_lista")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["titulo_form"] = "Nueva regla térmica"
        context["url_volver"] = reverse_lazy("configuracion:regla_lista")
        return context

    def form_valid(self, form):
        if form.instance.activa:
            ReglaTermica.objects.exclude(pk=form.instance.pk).update(activa=False)
        messages.success(self.request, "Regla térmica creada.")
        return super().form_valid(form)


class ReglaTermicaUpdateView(RolRequeridoMixin, UpdateView):
    model = ReglaTermica
    form_class = ReglaTermicaForm
    roles_permitidos = (ROL_ADMINISTRADOR,)
    template_name = "compartidos/formulario.html"
    success_url = reverse_lazy("configuracion:regla_lista")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["titulo_form"] = f"Editar regla — {self.object.nombre_perfil}"
        context["url_volver"] = reverse_lazy("configuracion:regla_lista")
        return context

    def form_valid(self, form):
        if form.instance.activa:
            ReglaTermica.objects.exclude(pk=form.instance.pk).update(activa=False)
        messages.success(
            self.request,
            f"Regla '{form.instance.nombre_perfil}' guardada (margen de auxilio: {form.instance.tiempo_tolerancia_min} min).",
        )
        return super().form_valid(form)
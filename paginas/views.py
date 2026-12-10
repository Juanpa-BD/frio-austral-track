from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView
from django.http import HttpResponseForbidden
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, TemplateView

from .forms import BootstrapFormMixin, RegistroUsuarioForm
from .permisos import (
    ROL_ADMINISTRADOR,
    ROL_CLIENTE,
    ROL_CONDUCTOR,
    ROL_GERENCIA,
    RolRequeridoMixin,
    es_admin,
    es_cliente,
    es_conductor,
    es_gerencia,
)


class LoginUsuarioView(LoginView):
    template_name = "paginas/login.html"
    redirect_authenticated_user = True

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        for field in form.fields.values():
            actual = field.widget.attrs.get("class", "")
            field.widget.attrs["class"] = f"{actual} form-control".strip()
        return form

    def form_valid(self, form):
        messages.success(self.request, f"Sesión iniciada como {form.get_user().get_username()}.")
        return super().form_valid(form)


class LogoutUsuarioView(LogoutView):
    http_method_names = ["post"]

    def dispatch(self, request, *args, **kwargs):
        if request.method != "POST":
            return HttpResponseForbidden("El cierre de sesión requiere una petición POST.")
        messages.info(request, "Has cerrado sesión.")
        return super().dispatch(request, *args, **kwargs)


class RegistroUsuarioView(CreateView):
    form_class = RegistroUsuarioForm
    template_name = "paginas/registro.html"
    success_url = reverse_lazy("inicio")

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        messages.success(self.request, "Cuenta creada correctamente.")
        return response


class CambiarTemaView(View):
    http_method_names = ["post"]

    def post(self, request, *args, **kwargs):
        tema = request.POST.get("tema", "oscuro")
        request.session["tema"] = "claro" if tema == "claro" else "oscuro"
        siguiente = request.POST.get("next") or reverse_lazy("inicio")
        if not str(siguiente).startswith("/"):
            siguiente = reverse_lazy("inicio")
        return redirect(siguiente)


class InicioRolView(LoginRequiredMixin, TemplateView):
    template_name = "paginas/panel_rol.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        if es_admin(user):
            rol_detectado = ROL_ADMINISTRADOR
        elif es_gerencia(user):
            rol_detectado = ROL_GERENCIA
        elif es_conductor(user):
            rol_detectado = ROL_CONDUCTOR
        elif es_cliente(user):
            rol_detectado = ROL_CLIENTE
        else:
            rol_detectado = "Usuario sin grupo asignado"
        context["rol_detectado"] = rol_detectado
        context["puede_configurar"] = es_admin(user)
        return context


class SoloAdministracionDemoView(RolRequeridoMixin, TemplateView):
    roles_permitidos = (ROL_ADMINISTRADOR,)
    template_name = "paginas/panel_rol.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["rol_detectado"] = f"{ROL_ADMINISTRADOR} (Zona protegida)"
        return context
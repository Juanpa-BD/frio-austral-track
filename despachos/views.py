from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, DeleteView, ListView, TemplateView, UpdateView

from flota.models import Camion
from paginas.permisos import (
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
from .forms import ConfirmarEntregaForm, CrearPedidoClienteForm, DespachoForm, RechazoDespachoForm
from .models import Despacho, ItemDespacho, ProductoRefrigerado


class DespachoListView(LoginRequiredMixin, ListView):
    model = Despacho
    template_name = "despachos/despacho_list.html"
    context_object_name = "despachos"
    paginate_by = 8

    def get_queryset(self):
        qs = Despacho.objects.select_related("cliente", "camion", "camion__conductor")
        user = self.request.user
        if es_cliente(user) and not (es_admin(user) or es_gerencia(user)):
            qs = qs.filter(cliente=user)
        elif es_conductor(user) and not (es_admin(user) or es_gerencia(user)):
            qs = qs.filter(camion__conductor=user)

        estado = (self.request.GET.get("estado") or "").strip()
        if estado:
            qs = qs.filter(estado_despacho=estado)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context["puede_crear"] = es_admin(user) or es_gerencia(user)
        context["puede_editar"] = es_admin(user)
        context["puede_eliminar"] = es_admin(user)
        context["puede_aprobar"] = es_admin(user) or es_gerencia(user)
        context["puede_operar_ruta"] = es_admin(user) or es_conductor(user)
        context["estado_filtro"] = self.request.GET.get("estado", "")
        return context


class DespachoCreateView(RolRequeridoMixin, CreateView):
    model = Despacho
    form_class = DespachoForm
    roles_permitidos = (ROL_ADMINISTRADOR, ROL_GERENCIA)
    template_name = "compartidos/formulario.html"
    success_url = reverse_lazy("despachos:lista")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["titulo_form"] = "Nuevo despacho refrigerado"
        context["url_volver"] = reverse_lazy("despachos:lista")
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        self.object.recalcular_totales()
        messages.success(self.request, f"Despacho {self.object.codigo} creado.")
        return response


class DespachoUpdateView(RolRequeridoMixin, UpdateView):
    model = Despacho
    form_class = DespachoForm
    roles_permitidos = (ROL_ADMINISTRADOR,)
    template_name = "compartidos/formulario.html"
    success_url = reverse_lazy("despachos:lista")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["titulo_form"] = f"Editar despacho {self.object.codigo}"
        context["url_volver"] = reverse_lazy("despachos:lista")
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        self.object.recalcular_totales()
        messages.success(self.request, f"Despacho {self.object.codigo} actualizado.")
        return response


class DespachoDeleteView(RolRequeridoMixin, DeleteView):
    model = Despacho
    roles_permitidos = (ROL_ADMINISTRADOR,)
    template_name = "compartidos/confirmar_eliminar.html"
    success_url = reverse_lazy("despachos:lista")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["titulo_eliminar"] = f"Eliminar despacho {self.object.codigo}"
        context["descripcion_objeto"] = f"Despacho {self.object.codigo} ({self.object.comuna})"
        context["url_cancelar"] = reverse_lazy("despachos:lista")
        return context

    def form_valid(self, form):
        codigo = self.object.codigo
        try:
            response = super().form_valid(form)
            messages.success(self.request, f"Despacho {codigo} eliminado.")
            return response
        except ProtectedError:
            messages.error(self.request, f"No se puede eliminar {codigo} por dependencias protegidas.")
            return redirect("despachos:lista")


class AprobarDespachoView(RolRequeridoMixin, View):
    roles_permitidos = (ROL_ADMINISTRADOR, ROL_GERENCIA)
    http_method_names = ["post"]

    def post(self, request, pk):
        despacho = get_object_or_404(Despacho, pk=pk)
        despacho.estado_despacho = Despacho.EstadoDespacho.EN_RUTA
        despacho.motivo_rechazo = ""
        despacho.save(update_fields=["estado_despacho", "motivo_rechazo", "actualizado_en"])
        messages.success(request, f"Despacho {despacho.codigo} aprobado y despachado en ruta.")
        return redirect("despachos:lista")


class RechazarDespachoView(RolRequeridoMixin, View):
    roles_permitidos = (ROL_ADMINISTRADOR, ROL_GERENCIA)

    def get(self, request, pk):
        despacho = get_object_or_404(Despacho, pk=pk)
        form = RechazoDespachoForm(initial={"motivo_rechazo": despacho.motivo_rechazo})
        return render(
            request,
            "compartidos/formulario.html",
            {
                "form": form,
                "titulo_form": f"Rechazar despacho {despacho.codigo}",
                "url_volver": reverse_lazy("despachos:lista"),
            },
        )

    def post(self, request, pk):
        despacho = get_object_or_404(Despacho, pk=pk)
        form = RechazoDespachoForm(request.POST)
        if not form.is_valid():
            return render(
                request,
                "compartidos/formulario.html",
                {
                    "form": form,
                    "titulo_form": f"Rechazar despacho {despacho.codigo}",
                    "url_volver": reverse_lazy("despachos:lista"),
                },
            )
        despacho.estado_despacho = Despacho.EstadoDespacho.RECHAZADO
        despacho.motivo_rechazo = form.cleaned_data["motivo_rechazo"]
        despacho.save(update_fields=["estado_despacho", "motivo_rechazo", "actualizado_en"])
        messages.warning(request, f"Despacho {despacho.codigo} rechazado.")
        return redirect("despachos:lista")


class CambiarEstadoRutaDespachoView(RolRequeridoMixin, View):
    roles_permitidos = (ROL_ADMINISTRADOR, ROL_CONDUCTOR)
    http_method_names = ["post"]

    def post(self, request, pk):
        qs = Despacho.objects.select_related("camion")
        if es_conductor(request.user) and not es_admin(request.user):
            qs = qs.filter(camion__conductor=request.user)
        despacho = get_object_or_404(qs, pk=pk)
        nuevo_estado = request.POST.get("estado_despacho")
        validos = {Despacho.EstadoDespacho.EN_RUTA, Despacho.EstadoDespacho.ENTREGADO}
        if nuevo_estado in validos:
            despacho.estado_despacho = nuevo_estado
            despacho.save(update_fields=["estado_despacho", "actualizado_en"])
            messages.success(request, f"Estado de {despacho.codigo} actualizado a {despacho.get_estado_despacho_display()}.")
        return redirect("despachos:lista")


class PortalClienteView(RolRequeridoMixin, TemplateView):
    roles_permitidos = (ROL_CLIENTE, ROL_ADMINISTRADOR)
    template_name = "despachos/portal_cliente.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        productos = list(ProductoRefrigerado.objects.filter(activo=True))
        if not productos:
            # Catálogo inicial idempotente si está vacío
            semilla = [
                ("Salmón Atlántico Trim D", "Caja 20 kg congelado", "Productos del Mar", 145000, 35),
                ("Merluza Austral Filete IQF", "Caja 15 kg congelado", "Productos del Mar", 98000, 40),
                ("Leche UHT Descremada Sur", "Pack 24 x 1 L refrigerado", "Lácteos", 26500, 60),
            ]
            for nombre, fmt, cat, precio, stock in semilla:
                prod, _ = ProductoRefrigerado.objects.get_or_create(
                    nombre=nombre,
                    defaults={
                        "formato": fmt,
                        "categoria": cat,
                        "precio_neto_clp": precio,
                        "stock_cajas": stock,
                        "activo": True,
                    },
                )
                productos.append(prod)

        mis_despachos = Despacho.objects.select_related("camion").prefetch_related("items__producto")
        if es_cliente(self.request.user) and not es_admin(self.request.user):
            mis_despachos = mis_despachos.filter(cliente=self.request.user)

        context.update(
            {
                "productos": productos,
                "mis_despachos": mis_despachos,
                "form_pedido": kwargs.get("form_pedido") or CrearPedidoClienteForm(),
            }
        )
        return context

    def post(self, request, *args, **kwargs):
        form = CrearPedidoClienteForm(request.POST)
        if not form.is_valid():
            ctx = self.get_context_data(form_pedido=form)
            return render(request, self.template_name, ctx)

        producto = form.cleaned_data["producto"]
        cantidad = form.cleaned_data["cantidad_cajas"]
        camion = Camion.objects.filter(activo=True).order_by("patente").first()
        if not camion:
            messages.error(request, "No hay camiones activos disponibles para asignar el despacho.")
            return redirect("despachos:portal_cliente")

        with transaction.atomic():
            prod_lock = ProductoRefrigerado.objects.select_for_update().get(pk=producto.pk)
            if prod_lock.stock_cajas < cantidad:
                form.add_error("cantidad_cajas", f"Stock insuficiente. Disponible: {prod_lock.stock_cajas} cajas.")
                ctx = self.get_context_data(form_pedido=form)
                return render(request, self.template_name, ctx)

            prod_lock.stock_cajas -= cantidad
            prod_lock.save(update_fields=["stock_cajas"])

            sufijo = timezone.now().strftime("%H%M%S")
            despacho = Despacho.objects.create(
                codigo=f"DES-{sufijo}-{request.user.id}",
                cliente=request.user,
                camion=camion,
                prioridad=form.cleaned_data["prioridad"],
                direccion_entrega=form.cleaned_data["direccion_entrega"].strip(),
                comuna=form.cleaned_data["comuna"].strip(),
                estado_despacho=Despacho.EstadoDespacho.EN_BODEGA,
                estado_pago=Despacho.EstadoPago.PENDIENTE,
                costo_despacho_clp=13000,
            )
            ItemDespacho.objects.create(
                despacho=despacho,
                producto=prod_lock,
                cantidad_cajas=cantidad,
                precio_unitario_clp=prod_lock.precio_neto_clp,
            )
            despacho.recalcular_totales()

        messages.success(
            request,
            f"Pedido {despacho.codigo} creado. Total calculado en servidor: ${despacho.total_clp:,} CLP.",
        )
        return redirect("despachos:portal_cliente")


class SeguimientoDespachoClienteView(LoginRequiredMixin, TemplateView):
    template_name = "despachos/seguimiento_cliente.html"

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
        context["despacho"] = despacho
        context["items"] = despacho.items.all()
        context["lecturas"] = despacho.camion.lecturas_iot.all()[:10]
        return context


class ConfirmarEntregaDespachoView(RolRequeridoMixin, View):
    roles_permitidos = (ROL_ADMINISTRADOR, ROL_CONDUCTOR)

    def _obtener_despacho(self, request, pk):
        qs = Despacho.objects.select_related("camion", "cliente")
        if es_conductor(request.user) and not es_admin(request.user):
            qs = qs.filter(camion__conductor=request.user)
        return get_object_or_404(qs, pk=pk)

    def get(self, request, pk):
        despacho = self._obtener_despacho(request, pk)
        form = ConfirmarEntregaForm(
            initial={"observaciones_entrega": despacho.observaciones_entrega}
        )
        return render(
            request,
            "compartidos/formulario.html",
            {
                "form": form,
                "titulo_form": f"Confirmar entrega con fotografía — {despacho.codigo}",
                "url_volver": reverse_lazy("despachos:lista"),
            },
        )

    def post(self, request, pk):
        despacho = self._obtener_despacho(request, pk)
        form = ConfirmarEntregaForm(request.POST, request.FILES)
        if not form.is_valid():
            return render(
                request,
                "compartidos/formulario.html",
                {
                    "form": form,
                    "titulo_form": f"Confirmar entrega con fotografía — {despacho.codigo}",
                    "url_volver": reverse_lazy("despachos:lista"),
                },
            )

        despacho.foto_entrega = form.cleaned_data["foto_entrega"]
        despacho.observaciones_entrega = (form.cleaned_data.get("observaciones_entrega") or "").strip()
        despacho.estado_despacho = Despacho.EstadoDespacho.ENTREGADO
        despacho.motivo_rechazo = ""
        despacho.save(
            update_fields=[
                "foto_entrega",
                "observaciones_entrega",
                "estado_despacho",
                "motivo_rechazo",
                "actualizado_en",
            ]
        )
        messages.success(request, f"Entrega de {despacho.codigo} confirmada con fotografía.")
        return redirect("despachos:lista")
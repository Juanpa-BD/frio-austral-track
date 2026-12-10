from django import forms
from django.contrib.auth.models import User

from flota.models import Camion
from paginas.forms import BootstrapFormMixin
from paginas.permisos import ROL_CLIENTE
from .models import Despacho, ProductoRefrigerado


class DespachoForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Despacho
        fields = [
            "codigo",
            "cliente",
            "camion",
            "prioridad",
            "direccion_entrega",
            "comuna",
            "estado_despacho",
            "estado_pago",
            "costo_despacho_clp",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        clientes = User.objects.filter(groups__name=ROL_CLIENTE, is_active=True).order_by("username")
        if clientes.exists():
            self.fields["cliente"].queryset = clientes
        self.fields["camion"].queryset = Camion.objects.filter(activo=True).order_by("patente")

    def clean_codigo(self):
        return (self.cleaned_data.get("codigo") or "").strip().upper()


class RechazoDespachoForm(BootstrapFormMixin, forms.Form):
    motivo_rechazo = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 3}),
        label="Motivo de rechazo",
        required=True,
    )

    def clean_motivo_rechazo(self):
        motivo = (self.cleaned_data.get("motivo_rechazo") or "").strip()
        if len(motivo) < 5:
            raise forms.ValidationError("Indica un motivo de rechazo claro (mínimo 5 caracteres).")
        return motivo


class CrearPedidoClienteForm(BootstrapFormMixin, forms.Form):
    producto = forms.ModelChoiceField(
        queryset=ProductoRefrigerado.objects.none(),
        label="Producto refrigerado",
    )
    cantidad_cajas = forms.IntegerField(
        min_value=1,
        max_value=500,
        initial=5,
        label="Cantidad de cajas",
    )
    comuna = forms.CharField(max_length=80, label="Comuna de destino")
    direccion_entrega = forms.CharField(max_length=200, label="Dirección de entrega")
    prioridad = forms.ChoiceField(
        choices=Despacho.Prioridad.choices,
        initial=Despacho.Prioridad.NORMAL,
        label="Prioridad",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["producto"].queryset = ProductoRefrigerado.objects.filter(
            activo=True,
            stock_cajas__gt=0,
        ).order_by("nombre")
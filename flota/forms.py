from django import forms
from django.contrib.auth.models import User

from paginas.forms import BootstrapFormMixin
from paginas.permisos import ROL_CONDUCTOR
from .models import Camion


class CamionForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Camion
        fields = [
            "patente",
            "mac_sensor_iot",
            "conductor",
            "ubicacion_actual",
            "latitud",
            "longitud",
            "temperatura_actual",
            "estado_operativo",
            "activo",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        conductores = User.objects.filter(groups__name=ROL_CONDUCTOR, is_active=True).order_by("username")
        if conductores.exists():
            self.fields["conductor"].queryset = conductores

    def clean_patente(self):
        patente = (self.cleaned_data.get("patente") or "").strip().upper()
        if len(patente) < 5:
            raise forms.ValidationError("Ingresa una patente válida (mínimo 5 caracteres).")
        return patente

    def clean_mac_sensor_iot(self):
        mac = (self.cleaned_data.get("mac_sensor_iot") or "").strip().upper()
        if len(mac) < 6:
            raise forms.ValidationError("Ingresa una dirección MAC válida para el sensor IoT.")
        return mac

    def clean_latitud(self):
        lat = self.cleaned_data.get("latitud")
        if lat is not None and not (-56.0 <= float(lat) <= -17.0):
            raise forms.ValidationError("La latitud debe estar dentro del rango geográfico de Chile.")
        return lat

    def clean_longitud(self):
        lon = self.cleaned_data.get("longitud")
        if lon is not None and not (-110.0 <= float(lon) <= -66.0):
            raise forms.ValidationError("La longitud debe estar dentro del rango geográfico de Chile.")
        return lon


class LecturaTermicaForm(BootstrapFormMixin, forms.Form):
    temperatura = forms.DecimalField(
        max_digits=5,
        decimal_places=1,
        label="Temperatura leída (°C)",
        widget=forms.NumberInput(attrs={"step": "0.1"}),
    )
    minutos_transcurridos = forms.IntegerField(
        min_value=1,
        max_value=240,
        initial=5,
        label="Minutos transcurridos desde última lectura",
    )
    origen_offline = forms.BooleanField(
        required=False,
        initial=False,
        label="Sincronizado desde caché offline",
    )
    guardar_sin_conexion = forms.BooleanField(
        required=False,
        initial=False,
        label="Simular sin señal / guardar en cola local del navegador",
    )

    def clean_temperatura(self):
        temp = self.cleaned_data.get("temperatura")
        if temp is not None and (float(temp) < -60.0 or float(temp) > 45.0):
            raise forms.ValidationError("Temperatura fuera de rango físico razonable (-60 °C a 45 °C).")
        return temp
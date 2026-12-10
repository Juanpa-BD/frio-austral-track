from django import forms

from paginas.forms import BootstrapFormMixin
from .models import ReglaTermica


class ReglaTermicaForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = ReglaTermica
        fields = [
            "nombre_perfil",
            "temp_optima_min",
            "temp_optima_max",
            "temp_prealerta",
            "temp_critica",
            "tiempo_tolerancia_min",
            "notificar_gerencia",
            "notificar_administrador",
            "notificar_cliente",
            "activa",
        ]

    def clean(self):
        cleaned = super().clean()
        opt_min = cleaned.get("temp_optima_min")
        opt_max = cleaned.get("temp_optima_max")
        pre = cleaned.get("temp_prealerta")
        crit = cleaned.get("temp_critica")
        tol = cleaned.get("tiempo_tolerancia_min")

        if opt_min is not None and opt_max is not None and opt_min >= opt_max:
            self.add_error("temp_optima_min", "Debe ser menor que la temperatura óptima máxima.")
        if opt_max is not None and pre is not None and opt_max > pre:
            self.add_error("temp_prealerta", "La prealerta no puede ser más fría que el rango óptimo máximo.")
        if pre is not None and crit is not None and pre >= crit:
            self.add_error("temp_critica", "El umbral crítico debe ser mayor (menos frío) que el de prealerta.")
        if tol is not None and tol < 1:
            self.add_error("tiempo_tolerancia_min", "Indica al menos 1 minuto de margen.")
        return cleaned
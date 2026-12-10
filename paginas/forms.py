from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group, User

from .permisos import ROLES_REGISTRO_PUBLICO


class BootstrapFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            css_actual = widget.attrs.get("class", "")
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs["class"] = f"{css_actual} form-check-input".strip()
            elif isinstance(widget, forms.Select):
                widget.attrs["class"] = f"{css_actual} form-select".strip()
            else:
                widget.attrs["class"] = f"{css_actual} form-control".strip()


class RegistroUsuarioForm(BootstrapFormMixin, UserCreationForm):
    first_name = forms.CharField(max_length=100, required=True, label="Nombre")
    last_name = forms.CharField(max_length=100, required=True, label="Apellido")
    email = forms.EmailField(required=True, label="Correo electrónico")
    tipo_cuenta = forms.ChoiceField(
        choices=ROLES_REGISTRO_PUBLICO,
        initial="Cliente",
        label="Tipo de cuenta",
    )

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "tipo_cuenta", "password1", "password2"]

    def clean_tipo_cuenta(self):
        rol = self.cleaned_data.get("tipo_cuenta")
        roles_validos = {codigo for codigo, _ in ROLES_REGISTRO_PUBLICO}
        if rol not in roles_validos:
            raise forms.ValidationError("Tipo de cuenta no permitido en el registro público.")
        return rol

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data["first_name"].strip()
        user.last_name = self.cleaned_data["last_name"].strip()
        user.email = self.cleaned_data["email"].strip().lower()
        if commit:
            user.save()
            grupo, _ = Group.objects.get_or_create(name=self.cleaned_data["tipo_cuenta"])
            user.groups.clear()
            user.groups.add(grupo)
        return user
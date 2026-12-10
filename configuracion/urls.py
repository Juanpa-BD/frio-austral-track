from django.urls import path

from .views import ReglaTermicaCreateView, ReglaTermicaListView, ReglaTermicaUpdateView

app_name = "configuracion"

urlpatterns = [
    path("reglas/", ReglaTermicaListView.as_view(), name="regla_lista"),
    path("reglas/nueva/", ReglaTermicaCreateView.as_view(), name="regla_crear"),
    path("reglas/<int:pk>/editar/", ReglaTermicaUpdateView.as_view(), name="regla_editar"),
]
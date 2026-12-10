from django.urls import path

from .views import CentroReportesView, CertificadoCadenaFrioView

app_name = "reportes"

urlpatterns = [
    path("", CentroReportesView.as_view(), name="centro"),
    path("certificado/<int:pk>/", CertificadoCadenaFrioView.as_view(), name="certificado"),
]
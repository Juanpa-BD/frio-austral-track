from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .permissions import obtener_rol_logistica


class LoginJWTSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)
        perfil = getattr(self.user, "perfil_logistica", None)
        data["usuario"] = {
            "id": self.user.id,
            "username": self.user.username,
            "nombre_completo": self.user.get_full_name() or self.user.username,
            "rol": obtener_rol_logistica(self.user),
            "sede": perfil.sede if perfil else None,
            "sede_display": perfil.get_sede_display() if perfil else None,
        }
        return data


class LoginJWTView(TokenObtainPairView):
    permission_classes = [AllowAny]
    serializer_class = LoginJWTSerializer


class RefreshJWTView(TokenRefreshView):
    permission_classes = [AllowAny]


class LogoutJWTView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if not refresh_token:
            return Response(
                {"detail": "Debe enviar el token 'refresh' para cerrar sesión."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except TokenError:
            return Response(
                {"detail": "Token de refresco inválido o ya revocado."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({"detail": "Sesión cerrada correctamente."}, status=status.HTTP_200_OK)
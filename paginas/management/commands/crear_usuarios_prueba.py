from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand

from paginas.permisos import ROLES_SISTEMA


class Command(BaseCommand):
    help = "Crea los grupos de roles y usuarios de prueba idempotentes para Frío-Austral Track."

    def handle(self, *args, **options):
        grupos = {}
        for nombre_rol in ROLES_SISTEMA:
            grupo, _ = Group.objects.get_or_create(name=nombre_rol)
            grupos[nombre_rol] = grupo

        usuarios_prueba = [
            ("admin_frio", "Tomás", "Vidal", "admin@frioaustral.cl", "FrioAdmin2026!", "Administrador", True),
            ("gerencia_frio", "Gabriela", "Rivas", "gerencia@frioaustral.cl", "FrioGerencia2026!", "Gerencia", False),
            ("conductor1", "Camila", "Barría", "camila.barria@frioaustral.cl", "FrioConductor2026!", "Conductor", False),
            ("conductor2", "Diego", "Andrade", "diego.andrade@frioaustral.cl", "FrioConductor2026!", "Conductor", False),
            ("cliente1", "Javiera", "Muñoz", "javiera.munoz@cliente.cl", "FrioCliente2026!", "Cliente", False),
        ]

        for username, nombre, apellido, email, password, rol, es_staff in usuarios_prueba:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "first_name": nombre,
                    "last_name": apellido,
                    "email": email,
                    "is_staff": es_staff,
                },
            )
            user.first_name = nombre
            user.last_name = apellido
            user.email = email
            user.is_staff = es_staff
            user.set_password(password)
            user.save()
            user.groups.clear()
            user.groups.add(grupos[rol])
            estado = "Creado" if created else "Actualizado"
            self.stdout.write(f"{estado}: {username} -> rol {rol}")
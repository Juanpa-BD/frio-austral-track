# Frío-Austral Track — Implementación del Anexo A (Gestión Logística y Operacional)

> **Alcance del Anexo A:** Este repositorio implementa el **Anexo A (Gestión logística y operacional)** del sistema **Frío-Austral Track** para las sedes de **Puerto Montt**, **Castro** y **Punta Arenas**, integrando un backend **Django REST Framework + JWT + MySQL** con un **frontend independiente en React (Vite)**.

---

## 1. Alcance y Componentes Entregados (Anexo A)

El código fuente incluye tanto el backend como el frontend necesarios para su ejecución:

* **Configuración y dependencias:**
  * Configuración del proyecto Django (`frio_austral/`), variables de entorno mediante `.env` / `.env.example` y dependencias Python en `requirements.txt`.
  * Configuración del frontend en `frontend/` (`package.json`, `vite.config.js` / scripts de Vite y `frontend/.env`).
* **Módulo `logistica/` (Anexo A):**
  * `models.py`: Modelos de dominio (`PerfilLogistica`, `VehiculoLogistica`, `RutaLogistica`, `CargaLogistica`, `ViajeLogistica`) y enumeraciones (`SedeOperativa`, `RolUsuarioLogistica`).
  * `migrations/`: Migraciones de base de datos para crear y mantener el esquema en MySQL.
  * `serializers.py`: Serializadores y validaciones de entrada/salida.
  * `services.py`: Reglas de negocio operacionales (`RN-A01` a `RN-A10`: disponibilidad de vehículos, solapamiento horario, capacidad de carga, flujo de estados y trazabilidad).
  * `permissions.py`: Permisos basados en roles (`administrador`, `encargado_operaciones`, `conductor`).
  * `views.py` y `urls.py`: Endpoints RESTful para autenticación JWT, dashboard operacional, vehículos, rutas, cargas y viajes.
* **Frontend independiente (`frontend/`):**
  * `src/api/client.js`: Cliente HTTP con Axios, inyección de `Bearer` token y renovación automática vía `/auth/refresh/`.
  * `src/App.jsx` y `src/index.css`: Interfaz de inicio/cierre de sesión, panel Bento oscuro para operación y vista adaptada de alto contraste para conductores.

---

## 2. Seguridad: Variables de Entorno y Credenciales

* **Sin secretos en el código:** Las claves secretas (`SECRET_KEY`), credenciales de base de datos y contraseñas de usuarios **no deben escribirse en el código fuente** ni subirse al repositorio.
* Configura los valores locales en `.env` (raíz del backend) y `frontend/.env` (frontend), asegurando que `.env` esté excluido en `.gitignore`.

---

## 3. Instalación y Configuración

### Requisitos previos

* Python 3.x con entorno virtual `.venv`
* MySQL en ejecución con la base de datos configurada
* Node.js y `npm`

### Backend (Django + DRF + MySQL)

1. Activa el entorno virtual desde la raíz del proyecto:

   ```powershell
   .\.venv\Scripts\activate
   ```

2. Instala dependencias (si aún no están instaladas) y verifica el proyecto:

   ```powershell
   pip install -r requirements.txt
   python manage.py check
   ```

3. Aplica las migraciones a MySQL:

   ```powershell
   python manage.py migrate
   ```

4. Inicia el servidor backend:

   ```powershell
   python manage.py runserver
   ```

### Frontend (React + Vite)

1. En otra terminal, ubica la carpeta del frontend e instala dependencias:

   ```powershell
   cd frontend
   npm install
   ```

2. Configura `frontend/.env` con la URL base de la API del Anexo A:

   ```env
   VITE_API_BASE_URL=http://127.0.0.1:8000/api/logistica
   ```

3. Inicia la aplicación frontend:

   ```powershell
   npm run dev
   ```

---

## 4. Creación y Acceso a Usuarios de Prueba

La aplicación **no cuenta con formulario de registro en la interfaz**, por lo que las cuentas de prueba se crean o actualizan desde el shell interactivo de Django asignando su `PerfilLogistica` (`rol`, `sede`, `numero_licencia` y `disponible`).

### Usuarios de prueba sugeridos para evaluación

| `username` | Rol (`RolUsuarioLogistica`) | Sede (`SedeOperativa`) | Licencia | Uso recomendado |
| :--- | :--- | :--- | :--- | :--- |
| `admin_prueba` | `administrador` | Puerto Montt | `""` | Acceso general y permisos elevados |
| `encargado_prueba` | `encargado_operaciones` | Castro | `""` | Gestión operativa de viajes, cargas y vehículos |
| `conductor_prueba` | `conductor` | Punta Arenas | `LIC-000000` | Vista de alto contraste y flujo de conductor |

### Paso a paso para crear o actualizar los usuarios

1. Con el entorno virtual activado y las migraciones aplicadas (`python manage.py migrate`), abre el shell interactivo de Django:

   ```powershell
   python manage.py shell
   ```

2. Reemplaza `<PASSWORD_PRUEBA>` por la contraseña local que desees asignar en cada cuenta, pega el siguiente bloque y presiona **Enter**:

   ```python
   from django.contrib.auth import get_user_model
   from logistica.models import PerfilLogistica, RolUsuarioLogistica, SedeOperativa
   
   User = get_user_model()
   
   # Reemplaza <PASSWORD_PRUEBA> por contraseñas definidas localmente para tus pruebas
   usuarios_prueba = [
       ("admin_prueba", "<PASSWORD_PRUEBA>", RolUsuarioLogistica.ADMINISTRADOR, SedeOperativa.PUERTO_MONTT, ""),
       ("encargado_prueba", "<PASSWORD_PRUEBA>", RolUsuarioLogistica.ENCARGADO_OPERACIONES, SedeOperativa.CASTRO, ""),
       ("conductor_prueba", "<PASSWORD_PRUEBA>", RolUsuarioLogistica.CONDUCTOR, SedeOperativa.PUNTA_ARENAS, "LIC-000000"),
   ]
   
   for username, password, rol, sede, licencia in usuarios_prueba:
       user, _ = User.objects.get_or_create(username=username)
       user.set_password(password)
       user.is_active = True
       if rol == RolUsuarioLogistica.ADMINISTRADOR:
           user.is_staff = True
           user.is_superuser = True
       user.save()
       PerfilLogistica.objects.update_or_create(
           usuario=user,
           defaults={
               "rol": rol,
               "sede": sede,
               "numero_licencia": licencia,
               "disponible": True,
           },
       )
   ```

3. Sal del shell escribiendo `exit()` y presionando **Enter**.

### Cómo iniciar sesión y verificar

1. Asegúrate de tener corriendo tanto el backend (`http://127.0.0.1:8000`) como el frontend (`http://localhost:5173`).
2. Abre `http://localhost:5173` en el navegador.
3. Ingresa el `username` y la contraseña definida para el usuario de prueba.
4. El frontend solicitará los tokens JWT al backend y cargará la vista correspondiente al rol.

---

## 5. Registro de Contribución Individual

Integrante: Juan Pablo Vilches Campos

Aportes: Modelado y migraciones del Anexo A, implementación de reglas de negocio y permisos por rol, desarrollo de endpoints DRF, integración del frontend en React con autenticación JWT y apoyo en pruebas locales.

Integrante: Matías Fuentealba

Aportes: Apoyo en la integración y validación de flujos entre frontend y backend, ejecución de pruebas locales y verificación de casos de prueba, y redacción/organización de documentación del proyecto (README.md).

## 6. Anexo de Uso de Inteligencia Artificial (IA)

* **Herramienta utilizada:** Asistente de IA conversacional (Gemini).
* **Uso realizado:** Apoyo en estructura del Anexo A, borradores de código y estilos, diagnóstico de errores y redacción de documentación.
* **Revisión y validación:** Todo el código y la configuración fueron revisados, adaptados al proyecto y probados en el entorno local con MySQL, Django y React.
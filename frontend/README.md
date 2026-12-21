# Frío-Austral Track (Anexo A) — Frontend

Interfaz web en **React + Vite** para el **Anexo A (Gestión logística y operacional)** de **Frío-Austral Track**, conectada al backend en **Django REST Framework + JWT**.

## Funcionalidades principales

* Autenticación mediante JWT (`access` y `refresh` token) con cierre de sesión y renovación automática de token.
* Panel operacional con indicadores (KPIs) y distribución por sede (**Puerto Montt**, **Castro** y **Punta Arenas**).
* Programación de viajes, gestión operativa de vehículos, rutas y cargas, y consulta del historial con filtros.
* Modo de alto contraste orientado a **conductores** para iniciar o finalizar viajes asignados.

## Requisitos y puesta en marcha

1. Asegúrate de tener el backend Django corriendo en `http://127.0.0.1:8000` (con MySQL configurado y migraciones aplicadas).

2. Instala las dependencias dentro de `frontend/`:

   ```bash
   npm install
   ```

3. Configura el archivo `frontend/.env` con la URL base de la API del Anexo A:

   ```env
   VITE_API_BASE_URL=http://127.0.0.1:8000/api/logistica
   ```

4. Inicia el servidor de desarrollo:

   ```bash
   npm run dev
   ```

## Usuarios de prueba (sin formulario de registro)

La aplicación **no incluye pantalla de registro**; el inicio de sesión utiliza usuarios creados en el backend de Django con su `PerfilLogistica` (`administrador`, `encargado_operaciones` o `conductor`).

Para crear o actualizar usuarios de prueba, ejecuta desde la **raíz del proyecto** (con el entorno virtual activo):

```powershell
python manage.py shell
```

Y ejecuta el script de creación/actualización de usuarios indicado en la sección **4. Creación y Acceso a Usuarios de Prueba** del `README.md` principal (`admin_prueba`, `encargado_prueba` y `conductor_prueba`). Luego abre `http://localhost:5173` e inicia sesión con el `username` y contraseña configurados.

---

## Notas de plantilla (Vite)

Este proyecto fue iniciado con React + Vite y utiliza los plugins oficiales (`@vitejs/plugin-react` o `@vitejs/plugin-react-swc`) y reglas de lint configuradas en el repositorio.
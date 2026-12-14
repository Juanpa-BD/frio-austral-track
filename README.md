# Frío-Austral Track

Sistema de monitoreo de cadena de frío, gestión de flota y despachos para **Distribuidora Alimenticia Frío-Austral S.A.** (desarrollado en Django para la entrega final y acompañado del prototipo de consola de la Evaluación Sumativa N.º 3).

## Repositorio
- GitHub: `https://github.com/Juanpa-BD/frio-austral-track.git`

---

## 1. Instalación y ejecución del sistema Django en otro PC

### Requisitos previos
- **Python 3** (se recomienda usar el mismo entorno o versión compatible con `requirements.txt`).
- **MySQL 8** instalado y en ejecución en el equipo destino.
- **Git** (opcional, si clonas desde GitHub).

### Pasos de instalación (Windows / PowerShell)

1. **Obtener el código**
   Clona el repositorio o descomprime el archivo `.zip` del proyecto (sin incluir `.venv` ni `.env` si ya venían generados):
   ```powershell
   git clone [https://github.com/Juanpa-BD/frio-austral-track.git](https://github.com/Juanpa-BD/frio-austral-track.git)
   cd frio-austral-track
2.   Crear y activar el entorno virtual
PowerShell
python -m venv .venv
.\.venv\Scripts\activate

3. Instalar dependencias
PowerShell
pip install --upgrade pip
pip install -r requirements.txt

4. Configurar variables de entorno (.env)
Crea un archivo .env en la raíz del proyecto (a partir de .env.example si está disponible) con tus credenciales locales de MySQL y clave secreta de Django:
Fragmento de código
SECRET_KEY=cambia-esta-clave-por-una-segura-en-local
DEBUG=True
DB_ENGINE=django.db.backends.mysql
DB_NAME=frio_austral_db
DB_USER=root
DB_PASSWORD=tu_password_mysql
DB_HOST=127.0.0.1
DB_PORT=3306
Nota: No subas el archivo .env con credenciales reales a GitHub ni lo incluyas en el .zip de entrega.

5. Crear la base de datos y aplicar migraciones
Crea la base de datos vacía en MySQL (por ejemplo, frio_austral_db) y luego ejecuta:
PowerShell
python manage.py makemigrations
python manage.py migrate

6. Crear usuario administrador o cargar datos de prueba
Puedes crear un superusuario para el panel administrativo:

PowerShell
python manage.py createsuperuser
O abrir la consola interactiva de Django para crear registros/usuarios de prueba:

PowerShell
python manage.py shell
Iniciar el servidor de desarrollo

PowerShell
python manage.py runserver
Abre en tu navegador: http://127.0.0.1:8000/

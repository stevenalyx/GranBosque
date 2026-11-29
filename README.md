# Bosque Seguro

Aplicación web de gestión para predios forestales, fuentes de agua, brigadas, personal y operativos. Incluye coordenadas GPS para predios y fuentes, mapa inicial, roles, auditoría, API REST y exportación CSV.

## Requisitos y arranque local

Use Python 3.10 para Django 3.2. Copie `.env.example` a `.env`, instale `requirements.txt` dentro de un entorno virtual y configure las credenciales de la base de datos. En XAMPP, inicia MySQL/MariaDB, crea la base `bosque` en phpMyAdmin y usa el usuario `root` (normalmente sin contraseña en instalaciones locales). No se conecta a phpMyAdmin por HTTP: Django se conecta al servidor de base de datos en `127.0.0.1:3306`.

```powershell
py -3.10 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m django --version
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

El comando de versión debe mostrar `3.2.25`. Si muestra `5.2.x`, el proyecto se está ejecutando fuera del entorno virtual: actívalo antes de correr `manage.py`.

Abra `http://127.0.0.1:8000/`. Datos de demostración (cambie estas claves antes de exponer el sistema): `admin / BosqueDemo2026!`, `operador / BosqueDemo2026!`, `consulta / BosqueDemo2026!`.

## Roles

- **Administrador:** altas, cambios, eliminación, historial y operaciones completas.
- **Operador:** altas, cambios y gestión del flujo de operativos.
- **Consulta:** lectura de módulos, dashboard y reportes.

La autorización se comprueba en el servidor en cada ruta de escritura. Toda petición POST de la web incluye CSRF. El API requiere sesión autenticada y limita POST a administradores y operadores.

## API

Las rutas `/api/predios/`, `/api/fuentes/`, `/api/brigadas/`, `/api/personal/` y `/api/operativos/` reciben `GET` y `POST` JSON. Requieren autenticación DRF (sesión web o Basic Auth sobre HTTPS). La salida está paginada.

## Despliegue en Render

1. Cree un servicio web Python y una base PostgreSQL. Configure las variables `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, `DJANGO_ALLOWED_HOSTS=su-dominio.onrender.com`, `DJANGO_CSRF_TRUSTED_ORIGINS=https://su-dominio.onrender.com`, `DB_ENGINE=django.db.backends.postgresql`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST` y `DB_PORT`.
2. Build command: `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate`.
3. Start command: `gunicorn bosque.wsgi:application` (agregue `gunicorn` a requisitos del hosting si usa este comando).
4. Cree el administrador con `python manage.py createsuperuser`. No use las cuentas demo en producción.

## Despliegue en PythonAnywhere

1. Clone el repositorio en una consola Bash, cree un virtualenv Python 3.9/3.10 e instale `requirements.txt`.
2. En Web, configure el virtualenv y el WSGI para cargar `bosque.wsgi.application`. Configure las variables de entorno en el archivo WSGI antes de `get_wsgi_application()`.
3. Configure PostgreSQL/MySQL mediante las variables `DB_*` (en MySQL puede usar el servicio de base de datos de la cuenta) y establezca `DJANGO_DEBUG=False`, `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS` y `DJANGO_CSRF_TRUSTED_ORIGINS`.
4. Ejecute `python manage.py migrate` y `python manage.py collectstatic --noinput`. Configure el mapeo de `/static/` hacia `staticfiles/` en la pestaña Web.

## GPS y evolución

`Predio` y `FuenteAgua` guardan latitud y longitud con validación de rango y de par. El dashboard muestra predios activos georreferenciados en Leaflet/OpenStreetMap. La ubicación es fija ingresada por un usuario; el seguimiento GPS en vivo requerirá consentimiento del personal, cliente móvil, política de retención y un canal de actualización autenticado.

Los recursos Bootstrap, Chart.js, Bootstrap Icons, Leaflet y mosaicos OpenStreetMap se consumen desde CDN/servicios externos; el despliegue necesita conexión a internet del navegador. Configure CSP y versiones/integridad CDN según las políticas del hosting antes de endurecer una política de seguridad de contenido.

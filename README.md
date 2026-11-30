# Nexo Comercial

MVP del sistema de investigación de mercado B2B asistido por IA (TP U4, curso de IA para
programadores, UTN).

- Aplicación publicada: https://nexo-comercial-yei8.onrender.com
- Documentación de la API: https://nexo-comercial-yei8.onrender.com/docs

## Cómo correrlo en local

### Requisitos

- Python 3.12
- Una base PostgreSQL de **desarrollo** (en este proyecto, la rama `desarrollo` de Neon)

### 1. Preparar el entorno (una sola vez)

    git clone git@github.com:maracarla/nexo-comercial.git
    cd nexo-comercial
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements-dev.txt

`requirements-dev.txt` instala lo de la aplicación (`requirements.txt`) más las herramientas
de desarrollo (pytest).

### 2. Configurar la conexión a la base (una sola vez)

Crear un archivo `.env` en la raíz del repo, con una línea:

    DATABASE_URL=postgresql://...cadena de la rama de desarrollo...

- El `.env` está en el `.gitignore`: **nunca se sube al repositorio**.
- Solo la conexión de **desarrollo**. La de producción vive únicamente en la configuración
  de Render.
- Permisos recomendados: `chmod 600 .env`.

### 3. Levantar la aplicación (cada vez)

    source .venv/bin/activate          # si la terminal es nueva
    uvicorn app.main:app --reload

Abrir en el navegador:

| Dirección | Qué muestra |
|---|---|
| http://127.0.0.1:8000 | La página de inicio |
| http://127.0.0.1:8000/salud | `{"estado":"ok"}`: la aplicación está viva |
| http://127.0.0.1:8000/salud/db | `{"base":"ok"}`: se conecta con la base |
| http://127.0.0.1:8000/docs | La documentación automática de la API |

Para detenerla: **Ctrl+C** en la terminal.

- `--reload` reinicia la aplicación al guardar un cambio. Es solo para desarrollo.
- Escucha en `127.0.0.1`: solo se puede abrir desde la misma máquina. No usar
  `--host 0.0.0.0` en desarrollo.

### 4. Correr las pruebas

    pytest -v                        # todas
    pytest -v -m "not integration"   # solo las rápidas, sin red
    pytest -v -m integration         # solo las que usan la base de desarrollo

### Problemas frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| `Address already in use` | Quedó otro uvicorn corriendo | Detenerlo con Ctrl+C en su terminal, o buscarlo con `ss -ltnp 'sport = :8000'` y detenerlo con `kill <pid>` |
| `No se puede acceder a este sitio web` en el navegador | La aplicación no está corriendo | Levantarla (paso 3) |
| `/salud/db` responde `{"base":"no disponible"}` | Falta `DATABASE_URL` o la base no responde | Revisar el `.env`; el detalle del error aparece en la terminal |
| `ModuleNotFoundError: No module named 'app'` | El comando no se corrió desde la raíz del repo | `cd` a la carpeta `nexo-comercial` |

## Documentación

- `docs/arquitectura.md`: capas, estructura de carpetas y qué tiene cada archivo (en preparación).
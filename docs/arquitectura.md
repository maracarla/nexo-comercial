# Arquitectura

> Actualizado: 2026-11-30

Cómo está organizado el código de Nexo Comercial: capas, carpetas, dependencias y reglas.
Es la foto actual del sistema: se actualiza cada vez que cambia la estructura.

## 1. Capas

| Capa | Pregunta que responde | Qué contiene |
|---|---|---|
| `app/domain/` | ¿Qué es y qué reglas hay? | Entidades, reglas del negocio, contratos y errores propios. **Puro**: no llama a nada de afuera |
| `app/application/` | ¿En qué orden se hacen las cosas? | Los casos de uso (por ejemplo, buscar o agregar una empresa) |
| `app/infrastructure/` | ¿Con qué herramienta concreta? | La base de datos (PostgreSQL con psycopg) y, más adelante, la IA (Gemini y Ollama) |
| `app/web/` | ¿Cómo entra y sale cada pedido? | Las rutas (FastAPI) y las plantillas (Jinja) |
| `app/config.py` | ¿De dónde salen los parámetros? | Lectura de las variables de entorno |
| `app/main.py` | ¿Qué piezas forman la aplicación? | Crea la aplicación y enchufa los routers |

**Regla para clasificar una pieza:** ¿qué cambio obligaría a tocarla?

| Si cambia… | Se toca |
|---|---|
| La base, el conector o el proveedor de IA | `infrastructure/` |
| Una regla del negocio | `domain/` |
| El orden de los pasos de un caso de uso | `application/` |
| Una pantalla o una URL | `web/` |
| Una credencial o un parámetro | Variables de entorno (ningún código) |

## 2. Estructura

Las carpetas aparecen cuando tienen archivos: hoy no existen `application/` ni las subcarpetas de
`domain/`.

    nexo-comercial/
    ├── app/
    │   ├── main.py                      ← crea FastAPI y enchufa los routers
    │   ├── config.py                    ← get_database_url(): lee DATABASE_URL al usarla
    │   ├── domain/
    │   │   └── errors.py                ← NexoError y derivadas
    │   ├── infrastructure/
    │   │   └── database/
    │   │       └── connection.py        ← get_connection(): abre la conexión a PostgreSQL
    │   └── web/
    │       ├── rendering.py             ← configuración de Jinja, compartida por las rutas
    │       ├── routes/
    │       │   ├── inicio.py            ← GET /  (página de inicio)
    │       │   └── salud.py             ← GET /salud y GET /salud/db
    │       └── templates/
    │           └── inicio.html
    ├── tests/                           ← misma forma que app/
    │   ├── test_config.py
    │   └── infrastructure/database/
    │       └── test_connection.py
    ├── docs/
    │   └── arquitectura.md              ← este documento
    ├── requirements.txt                 ← dependencias de la aplicación (producción)
    ├── requirements-dev.txt             ← producción + herramientas de desarrollo
    ├── pyproject.toml                   ← configuración de pytest
    ├── .python-version                  ← Python 3.12 (lo lee Render)
    ├── .gitignore
    └── README.md                        ← qué es, cómo correrlo en local, cómo probarlo

Cada carpeta de `app/` tiene un `__init__.py` vacío, que la marca como paquete importable.

## 3. Dependencias entre capas

    web ──► application ──► domain (reglas, contratos, errores)
                               ▲
             infrastructure ───┘ implementa los contratos

- `domain/` no importa nada de las otras capas.
- `infrastructure/` implementa los contratos de `domain/` (con `typing.Protocol`).
- `web/` llama a `application/`, nunca directo a `infrastructure/`.

**Excepción documentada:** `web/routes/salud.py` (`/salud/db`) llama directo a
`infrastructure/database/connection.py`, porque un chequeo técnico de conexión no tiene reglas de
negocio. **No se toma como modelo** para las pantallas.

## 4. Errores

| Capa | Qué hace |
|---|---|
| `domain/errors.py` | Define los errores propios: `NexoError` (base), `ConfigurationError`, `DatabaseUnavailableError` |
| `infrastructure/` | Traduce el error técnico a uno propio, conservando el original como causa (`raise … from error`) |
| `web/` | Atrapa `NexoError` y responde sin detalles técnicos; el detalle va al log. Un error inesperado no se atrapa: FastAPI responde `500` y lo registra |
| Quien hace una consulta | Maneja los errores de esa consulta (por ejemplo, un CUIT duplicado es una regla del negocio, no un error técnico) |

Ningún mensaje ni log muestra credenciales.

## 5. Configuración y entornos

| Variable | Para qué | Dónde se define |
|---|---|---|
| `DATABASE_URL` | Conexión a PostgreSQL | Desarrollo: archivo `.env` (no se sube al repositorio). Producción: configuración privada del hosting |

- `config.py` lee la variable **al usarla**, no al arrancar: si falta, solo falla lo que necesita
  la base (`/salud/db` responde `503`), y el resto de la aplicación sigue respondiendo.
- Desarrollo y producción usan **bases separadas** (dos ramas de Neon). El código es el mismo.

| Ruta | Qué comprueba |
|---|---|
| `GET /salud` | Que la aplicación está viva. No consulta la base. Es el Health Check del hosting |
| `GET /salud/db` | Que la aplicación se conecta con la base (`SELECT 1`) |

## 6. Nombres

- **Técnico, en inglés:** capas, conexión, configuración, errores (`get_connection()`,
  `ConfigurationError`).
- **Vocabulario del negocio, en español**, igual que en el modelo de datos (`Empresa`,
  `nombre_comercial`, `registrar_interaccion`).
- **Pantallas** (rutas y plantillas), en español: `inicio.py`, `inicio.html`.
- **Lo que ve el usuario**, en español.

Ante la duda: si el término pertenece al negocio (figura en el modelo de datos), va en español.

## 7. Estándares

- **PEP 8** para el estilo.
- **PEP 257** con docstrings en **formato Google** (`Args`, `Returns`, `Raises`) en toda función o
  clase que use otra capa.
- **Conventional Commits** en los mensajes de commit (`feat`, `fix`, `refactor`, `test`, `build`,
  `docs`).

## 8. Pruebas

- **pytest**, con `tests/` en la misma forma que `app/`.
- **Unitarias:** sin red ni base; se corren siempre.
- **De integración** (etiqueta `integration`): contra la base de **desarrollo**; se saltean si no
  hay `DATABASE_URL`. **Nunca contra producción.**
- Cómo se corren: ver el README.

## 9. Dependencias

| Archivo | Contenido |
|---|---|
| `requirements.txt` | Solo las dependencias directas de la aplicación, con versión exacta. Es lo que instala el hosting |
| `requirements-dev.txt` | `-r requirements.txt` más las herramientas de desarrollo (pytest) |

Al instalar un paquete se agrega su línea en la lista que corresponde. Sus dependencias no se
listan: las resuelve pip.

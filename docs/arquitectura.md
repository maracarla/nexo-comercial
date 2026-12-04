# Arquitectura

> Actualizado: 2026-12-04

Cómo está organizado el código de Nexo Comercial: capas, carpetas, dependencias y reglas.
Es la foto actual del sistema: se actualiza cada vez que cambia la estructura.

## 1. Capas

| Capa | Pregunta que responde | Qué contiene |
|---|---|---|
| `app/domain/` | ¿Qué es y qué reglas hay? | Entidades, reglas del negocio, contratos y errores propios. **Puro**: no llama a nada de afuera |
| `app/application/` | ¿En qué orden se hacen las cosas? | Los casos de uso (por ejemplo, iniciar sesión, o buscar o agregar una empresa) |
| `app/infrastructure/` | ¿Con qué herramienta concreta? | La base de datos (PostgreSQL con psycopg) y, más adelante, la IA (Gemini y Ollama) |
| `app/web/` | ¿Cómo entra y sale cada pedido? | Las rutas (FastAPI), las plantillas (Jinja) y el control de la sesión |
| `app/config.py` | ¿De dónde salen los parámetros? | Lectura de las variables de entorno |
| `app/main.py` | ¿Qué piezas forman la aplicación? | Crea la aplicación, el middleware de sesión, los dos grupos de rutas y el manejo de errores |

**Regla para clasificar una pieza:** ¿qué cambio obligaría a tocarla?

| Si cambia… | Se toca |
|---|---|
| La base, el conector o el proveedor de IA | `infrastructure/` |
| Una regla del negocio (por ejemplo, quién puede entrar) | `domain/` |
| El orden de los pasos de un caso de uso | `application/` |
| Una pantalla, una URL o cómo se maneja la sesión | `web/` |
| Una credencial o un parámetro | Variables de entorno (ningún código) |

## 2. Estructura

Las carpetas aparecen cuando tienen archivos.

    nexo-comercial/
    ├── app/
    │   ├── main.py                      ← FastAPI, sesión, rutas públicas y protegidas, errores
    │   ├── config.py                    ← DATABASE_URL, SESSION_SECRET, ENTORNO, SESSION_COOKIE_SECURE
    │   ├── domain/
    │   │   ├── errors.py                ← NexoError y derivadas
    │   │   └── usuario.py               ← Usuario (sin credenciales) y la regla puede_entrar()
    │   ├── application/
    │   │   └── acceso.py                ← iniciar_sesion() y usuario_que_puede_entrar()
    │   ├── infrastructure/
    │   │   └── database/
    │   │       ├── connection.py        ← get_connection(): abre la conexión a PostgreSQL
    │   │       └── usuarios.py          ← consultas de usuarios (el hash, solo para el inicio de sesión)
    │   └── web/
    │       ├── rendering.py             ← configuración de Jinja, compartida por las rutas
    │       ├── sesion.py                ← el control de cada pedido protegido: los dos relojes y el usuario
    │       ├── routes/
    │       │   ├── acceso.py            ← GET y POST /login (públicas), POST /logout (protegida)
    │       │   ├── inicio.py            ← GET / (protegida)
    │       │   └── salud.py             ← GET /salud y GET /salud/db (públicas)
    │       └── templates/
    │           ├── error.html           ← página genérica, sin detalles técnicos
    │           ├── inicio.html
    │           └── login.html
    ├── scripts/
    │   └── generar_hash.py              ← genera el hash Argon2id de una contraseña, sin guardarla
    ├── db/                              ← scripts SQL numerados y su registro (db/README.md)
    ├── tests/                           ← misma forma que app/, más conftest.py
    ├── docs/
    │   ├── arquitectura.md              ← este documento
    │   └── dependencias.md              ← qué biblioteca se usa para qué
    ├── requirements.txt                 ← dependencias de la aplicación (producción)
    ├── requirements-dev.txt             ← producción + herramientas de desarrollo
    ├── pyproject.toml                   ← configuración de pytest
    ├── .python-version                  ← Python 3.12 (lo lee Render)
    ├── .gitignore
    └── README.md                        ← qué es, cómo correrlo en local, cómo probarlo

Cada carpeta de `app/` tiene un `__init__.py` vacío, que la marca como paquete importable.

## 3. Dependencias entre capas

    web ──► application ──► domain (reglas, contratos, errores)
                │              ▲
                │              └── infrastructure implementa los contratos (la IA)
                └──► infrastructure/database (la base, directo: ver abajo)

- `domain/` no importa nada de las otras capas.
- `web/` llama a `application/`, nunca directo a `infrastructure/`.
- **Cuándo una herramienta va detrás de un contrato** (un `typing.Protocol` en `domain/`), y cuándo se
  usa directo: cuando se cumple **al menos una** de estas condiciones:
  1. tiene o va a tener **más de una implementación**;
  2. hay que **reemplazarla en las pruebas** y no se puede de forma simple;
  3. es un **servicio externo** que cuesta dinero, es lento o puede no estar.

  Si no se cumple ninguna, se usa directo, desde una sola capa (`infrastructure/`).

| Herramienta | 1 | 2 | 3 | Resultado |
|---|---|---|---|---|
| IA (Gemini en producción, Ollama en desarrollo) | Sí | Sí | Sí | **Contrato** en `domain/`, implementaciones en `infrastructure/` |
| PostgreSQL | No (una sola base) | No (en las pruebas se reemplaza con `monkeypatch`) | No | **Directo:** `application/` usa `infrastructure/database/` |

- **La conexión la abre `application/`, una por pedido** (`with get_connection() as connection:`), y se
  la pasa a las funciones de `infrastructure/database/`. Así, varias consultas del mismo caso de uso
  comparten la transacción: se confirman o se deshacen juntas.
- Decisión del 04/12/2026 (maestro, sección 11.1). El criterio general está en
  `metodologia/lineamientos/principios/` del repositorio del curso.

**Excepción documentada:** `web/routes/salud.py` (`/salud/db`) llama directo a
`infrastructure/database/connection.py`, porque un chequeo técnico de conexión no tiene reglas de
negocio. **No se toma como modelo** para las pantallas.

## 4. Acceso con usuario

Un pedido de inicio de sesión recorre las capas así:

    navegador ── POST /login ──► web/routes/acceso.py        recibe el formulario
                                    │ iniciar_sesion(usuario, contraseña)
                                    ▼
                                 application/acceso.py         abre UNA conexión
                                    │ buscar_para_inicio_de_sesion(conexión, usuario)
                                    ▼
                                 infrastructure/.../usuarios.py   SELECT: devuelve (usuario, hash)
                                    ▲
                                 application: verifica con Argon2id y usuario.puede_entrar()
                                    │ devuelve el usuario o None, nunca el hash
                                    ▲
                                 web: abre la sesión y redirige a /, o muestra el mensaje único

- **El hash no sale de `application/`**: la web recibe el usuario o `None`.
- **Rutas cerradas por defecto:** `main.py` arma un grupo de rutas protegidas con
  `dependencies=[Depends(usuario_actual)]`. Toda pantalla nueva va en ese grupo. Las públicas son solo
  `/login`, `/salud` y `/salud/db`.
- **En cada pedido protegido**, `web/sesion.py` controla la sesión (30 minutos de inactividad y 8 horas
  absolutas) y le pide a `application/` que el usuario siga existiendo, activo y con el rol Gerente.
- El detalle de las decisiones (Argon2id, cookie firmada, expiración, contraseñas): maestro, sección
  11.1. Qué protege cada medida: `aprendizajes/autenticacion_y_autorizacion.md`.

## 5. Errores

| Capa | Qué hace |
|---|---|
| `domain/errors.py` | Define los errores propios: `NexoError` (base), `ConfigurationError`, `DatabaseUnavailableError`, `DatabaseQueryError` |
| `infrastructure/` | Traduce el error técnico a uno propio, conservando el original como causa (`raise … from error`) |
| `web/` | Atrapa `NexoError` y responde sin detalles técnicos: `/salud/db` responde `503` "no disponible", y el resto, la página `error.html` con `503`. El detalle va al log. Un error inesperado no se atrapa: FastAPI responde `500` y lo registra |
| `web/sesion.py` | Sin una sesión válida lanza `SesionRequeridaError`, que no es un `NexoError`: `main.py` la convierte en una redirección a `/login` |
| Quien hace una consulta | Maneja los errores de esa consulta (por ejemplo, un CUIT duplicado es una regla del negocio, no un error técnico) |

Ningún mensaje ni log muestra credenciales, contraseñas ni hashes.

## 6. Configuración y entornos

| Variable | Para qué | Desarrollo (`.env` de la dell, no se sube) | Producción (Render → Environment) |
|---|---|---|---|
| `DATABASE_URL` | Conexión a PostgreSQL, con el usuario de base `nexo_app` | Rama `desarrollo` | Rama `production` |
| `SESSION_SECRET` | Firma la cookie de sesión. **Distinta en cada entorno** | Sí | Sí |
| `ENTORNO` | `desarrollo` habilita `/docs`, `/redoc` y `/openapi.json` | `desarrollo` | **No se define**: sin ella, la aplicación se comporta como producción |
| `SESSION_COOKIE_SECURE` | `no` desactiva `Secure` en la cookie, solo en desarrollo | No hace falta (Chrome la acepta en `127.0.0.1`) | **Nunca**: en producción se ignora |

- `DATABASE_URL` se lee **al usarla**: si falta, solo falla lo que necesita la base.
- `SESSION_SECRET` se lee **al arrancar**: si falta, la aplicación no arranca, a propósito.
- Desarrollo y producción usan **bases separadas** (dos ramas de Neon). El código es el mismo.

| Ruta | Qué comprueba |
|---|---|
| `GET /salud` | Que la aplicación está viva. No consulta la base. Es el Health Check de Render |
| `GET /salud/db` | Que la aplicación se conecta con la base (`SELECT 1`) |

## 7. Nombres

- **Técnico, en inglés:** capas, conexión, configuración, errores (`get_connection()`,
  `ConfigurationError`, `is_development()`).
- **Vocabulario del negocio, en español**, igual que en el modelo de datos (`Usuario`,
  `usuario_acceso`, `hash_contrasena`, `iniciar_sesion`).
- **Pantallas** (rutas y plantillas), en español: `inicio.py`, `login.html`.
- **Lo que ve el usuario**, en español.

Ante la duda: si el término pertenece al negocio (figura en el modelo de datos), va en español.

## 8. Estándares

- **PEP 8** para el estilo.
- **PEP 257** con docstrings en **formato Google** (`Args`, `Returns`, `Raises`) en toda función o
  clase que use otra capa.
- **Conventional Commits** en los mensajes de commit (`feat`, `fix`, `refactor`, `test`, `build`,
  `docs`).
- **SQL siempre parametrizado** (`%s` con los valores aparte), nunca armado con `f"..."`, `+` ni `%`.

## 9. Pruebas

- **pytest**, con `tests/` en la misma forma que `app/`. `tests/conftest.py` define una clave de
  sesión solo para las pruebas.
- **Unitarias:** sin red ni base; lo que hay alrededor (la base, el reloj) se reemplaza con
  `monkeypatch`. Se corren siempre.
- **De integración** (etiqueta `integration`): contra la base de **desarrollo**. **Nunca contra
  producción.**
- **Las rutas** se prueban con el `TestClient` de FastAPI (necesita `httpx2`), con
  `base_url="https://testserver"` para que guarde la cookie `Secure`.
- **Ninguna prueba usa contraseñas reales:** donde hace falta un hash, se genera con una contraseña
  inventada.
- Cómo se corren: `pytest -v` (todas), `pytest -v -m integration` (solo las de la base).

## 10. Dependencias

| Archivo | Contenido |
|---|---|
| `requirements.txt` | Las dependencias directas de la aplicación, con versión exacta, más las que hubo que fijar (con un comentario). Es lo que instala Render |
| `requirements-dev.txt` | `-r requirements.txt` más las herramientas de desarrollo (`pytest`, `httpx2`) |

Para qué se usa cada una y por qué: `docs/dependencias.md`.

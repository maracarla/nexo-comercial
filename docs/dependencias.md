# Dependencias

> Actualizado: 2026-12-04

Qué bibliotecas usa Nexo Comercial, para qué y por qué esas. Es la foto actual: se actualiza cada
vez que se instala, se reemplaza o se saca una biblioteca (procedimiento: `guia_desarrollo.md`,
sección 5, en el repositorio del curso).

## 1. Cómo se organizan

| Lista | Qué tiene | Quién la instala |
|---|---|---|
| `requirements.txt` | Lo que usa **la aplicación** (se importa en `app/`) | La dell y Render, en cada despliegue |
| `requirements-dev.txt` | `-r requirements.txt` más las **herramientas de desarrollo** (pruebas) | Solo la dell. Render no la instala |

- **Solo se anota lo que se instala a mano** (`pip install <paquete>`), con la versión exacta. Sus
  dependencias no se anotan: cada paquete declara qué necesita y pip lo instala solo.
- **Excepción:** una dependencia que hubo que **fijar** porque una versión nueva rompe algo. Va con un
  comentario que explica por qué (sección 4).
- **Nunca `pip freeze > requirements.txt`:** mezclaría lo elegido con todo lo que vino de arrastre, y
  no se sabría qué se puede sacar.

## 2. La aplicación (`requirements.txt`)

| Biblioteca | Versión | Para qué la usa el proyecto | Por qué esa | Dónde se usa |
|---|---|---|---|---|
| `fastapi` | 0.165.0 | El framework web: recibe cada pedido, lo manda a la función que corresponde y arma la respuesta | Decisión del 29/11: simple, moderno, con validación de datos y documentación automática | `app/main.py`, `app/web/` |
| `uvicorn` | 0.55.0 | El servidor que ejecuta la aplicación y atiende los pedidos HTTP, en la dell y en Render | Es el servidor recomendado para FastAPI | El comando de arranque (`uvicorn app.main:app`) |
| `Jinja2` | 3.1.6 | Las plantillas HTML: las pantallas se generan en el servidor, con los datos ya puestos | Decisión del 29/11: pantallas generadas en el servidor, sin un framework de JavaScript. Escapa el HTML solo (protege contra la inyección de código en la página) | `app/web/rendering.py`, `app/web/templates/` |
| `psycopg[binary]` | 3.3.9 | La conexión con PostgreSQL (Neon) y las consultas SQL | Decisión del 29/11: SQL directo, sin ORM, con consultas parametrizadas (protegen contra la inyección SQL). `[binary]` trae la versión ya compilada, que no necesita instalar nada más en la máquina | `app/infrastructure/database/` |
| `python-dotenv` | 1.2.4 | Lee el archivo `.env` de la dell y carga sus variables (conexión a la base, clave de sesión, entorno) | Evita escribir secretos en el código. En Render no hay `.env`: las variables vienen de su configuración | `app/config.py` |
| `argon2-cffi` | 25.1.0 | Genera y verifica el hash de las contraseñas con Argon2id | Decisión del 04/12: primera opción de OWASP para contraseñas, y sin el límite de 72 bytes de bcrypt | `app/application/acceso.py`, `scripts/generar_hash.py` |
| `itsdangerous` | 2.2.0 | Firma la cookie de sesión, para que no se pueda modificar | La usa el middleware de sesión de Starlette (`SessionMiddleware`), que no la instala solo | `app/main.py` (a través del middleware) |
| `python-multipart` | 0.0.34 | Lee lo que se envía desde un formulario HTML (por ejemplo, el de `/login`) | FastAPI la necesita para `Form()`, y no la instala solo. Todas las pantallas con formularios la usan | `app/web/routes/acceso.py` (y las pantallas que vengan) |

## 3. Desarrollo (`requirements-dev.txt`)

| Biblioteca | Versión | Para qué | Por qué esa |
|---|---|---|---|
| `pytest` | 9.2.0 | Las pruebas automáticas (`pytest -v`) | La herramienta estándar en Python: las pruebas son funciones con `assert` |
| `httpx2` | 2.18.0 | El navegador de mentira de las pruebas (`TestClient`), que hace pedidos a la aplicación sin abrir un navegador | **Reemplazó a `httpx` el 04/12:** con `httpx`, Starlette avisaba que ese camino está desaconsejado y que lo va a quitar. Antes de desinstalar `httpx` se comprobó que ningún otro paquete lo necesitaba (`pip show httpx`, línea `Required-by` vacía) |

## 4. Dependencias fijadas a mano (excepciones)

| Biblioteca | Versión | Quién la trae | Por qué está fijada | Cuándo revisarla |
|---|---|---|---|---|
| `opentelemetry-api` | 1.45.2 | `fastapi` (pide "1.44.0 o más nueva"), para su telemetría: el registro automático de cómo funciona cada pedido | **04/12:** al desplegar en Render, que instala todo de cero, entró la 1.46.0. Con esa versión, la telemetría de `fastapi` 0.165.0 falla en cada pedido (`TypeError` en `get_logger`): hasta `/salud` respondía 500, el control de salud de Render fallaba y el despliegue terminó en `Failed` después de 15 minutos de reintentos. En la dell estaba la 1.45.2, que funciona | Al actualizar `fastapi`: probar sin la línea fijada, y sacarla si la versión nueva funciona |

**Lo que enseñó este caso:** la dell y Render no instalan exactamente lo mismo. La dell conserva lo
que se instaló en su momento; Render instala de cero y toma lo más nuevo que permita
`requirements.txt`. Por eso algo que anda en la dell puede no arrancar en Render. **Mejora
pendiente:** un archivo de restricciones (*constraints*) con las versiones exactas de todo lo que se
probó, para que Render instale lo mismo que la dell.

## 5. Lo que no se anota (dependencias de las dependencias)

Vienen solas al instalar las de arriba. Algunos ejemplos, para reconocerlas en la salida de pip:

| Biblioteca | La trae | Para qué |
|---|---|---|
| `starlette` | `fastapi` | La base de FastAPI: rutas, middleware de sesión, respuestas |
| `pydantic` | `fastapi` | La validación de los datos de los pedidos |
| `argon2-cffi-bindings`, `cffi`, `pycparser` | `argon2-cffi` | El puente con la implementación de Argon2 escrita en C |
| `psycopg-binary` | `psycopg[binary]` | La versión compilada del conector |
| `MarkupSafe` | `Jinja2` | El escape del HTML |

**Para ver qué trae un paquete:** `pip show <paquete>`, línea `Requires`. **Para ver quién usa un
paquete** (antes de desinstalarlo): la línea `Required-by`.

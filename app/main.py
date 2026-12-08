"""Punto de entrada de la aplicación: configuración, sesión, rutas y manejo de errores."""

import logging

from fastapi import APIRouter, Depends, FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from starlette.middleware.sessions import SessionMiddleware

from app.config import get_session_secret, is_development, session_cookie_secure
from app.domain.errors import NexoError
from app.web.rendering import STATIC_DIR, templates
from app.web.routes import acceso, empresas, inicio, priorizadas, salud
from app.web.sesion import INACTIVIDAD_MAXIMA_SEGUNDOS, SesionRequeridaError, usuario_actual

logger = logging.getLogger(__name__)

# La documentación automática (/docs, /redoc y /openapi.json) existe solo en desarrollo.
_con_documentacion = is_development()

app = FastAPI(
    title="Nexo Comercial",
    docs_url="/docs" if _con_documentacion else None,
    redoc_url="/redoc" if _con_documentacion else None,
    openapi_url="/openapi.json" if _con_documentacion else None,
)

# Sesión en una cookie firmada. Si falta SESSION_SECRET, la aplicación no arranca.
app.add_middleware(
    SessionMiddleware,
    secret_key=get_session_secret(),
    max_age=INACTIVIDAD_MAXIMA_SEGUNDOS,
    same_site="lax",
    https_only=session_cookie_secure(),
)

# Archivos estáticos (CSS): públicos, porque los usa también la pantalla de inicio de sesión.
# En static/ nunca va nada privado.
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# Rutas públicas: lo mínimo para entrar y para que Render controle la aplicación.
app.include_router(salud.router)
app.include_router(acceso.router_publico)

# Rutas protegidas: todo lo que se incluye acá exige una sesión válida.
# Una pantalla nueva se agrega a este grupo, y queda protegida sin hacer nada más.
protegidas = APIRouter(dependencies=[Depends(usuario_actual)])
protegidas.include_router(inicio.router)
protegidas.include_router(empresas.router)
protegidas.include_router(priorizadas.router)
protegidas.include_router(acceso.router_protegido)
app.include_router(protegidas)


@app.exception_handler(SesionRequeridaError)
async def redirigir_al_inicio_de_sesion(request: Request, error: SesionRequeridaError):
    """Sin una sesión válida, lleva al formulario de inicio de sesión."""
    return RedirectResponse("/login", status_code=303)


@app.exception_handler(NexoError)
async def mostrar_error_generico(request: Request, error: NexoError):
    """Muestra una página sin detalles técnicos. El detalle queda en el log."""
    logger.error("Falló el pedido a %s", request.url.path, exc_info=error)
    return templates.TemplateResponse(request, "error.html", {}, status_code=503)
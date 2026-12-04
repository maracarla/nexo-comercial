"""Rutas del inicio y el cierre de sesión."""

from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.application import acceso
from app.web.rendering import templates
from app.web.sesion import abrir_sesion, cerrar_sesion

# El mismo mensaje para cualquier rechazo: no revela qué usuarios existen.
MENSAJE_INGRESO_RECHAZADO = "Usuario o contraseña incorrectos."

# Rutas públicas: se pueden usar sin sesión.
router_publico = APIRouter()

# Rutas protegidas: main.py las pone en el grupo que exige sesión.
router_protegido = APIRouter()


@router_publico.get("/login", response_class=HTMLResponse)
def ver_inicio_de_sesion(request: Request):
    """Muestra el formulario de inicio de sesión."""
    return _pantalla_inicio_de_sesion(request)


@router_publico.post("/login", response_class=HTMLResponse)
def iniciar_sesion(
    request: Request,
    usuario_acceso: Annotated[str, Form()],
    contrasena: Annotated[str, Form()],
):
    """Recibe el formulario: si los datos son correctos, abre la sesión y lleva al inicio."""
    usuario = acceso.iniciar_sesion(usuario_acceso, contrasena)
    if usuario is None:
        return _pantalla_inicio_de_sesion(
            request,
            error=MENSAJE_INGRESO_RECHAZADO,
            usuario_acceso=usuario_acceso,
            status_code=401,
        )
    abrir_sesion(request, usuario)
    return RedirectResponse("/", status_code=303)


@router_protegido.post("/logout")
def cerrar_sesion_y_salir(request: Request):
    """Cierra la sesión y lleva al formulario de inicio de sesión."""
    cerrar_sesion(request)
    return RedirectResponse("/login", status_code=303)


def _pantalla_inicio_de_sesion(
    request: Request, error: str = "", usuario_acceso: str = "", status_code: int = 200
):
    """Arma la pantalla de inicio de sesión, con el mensaje de error si lo hay."""
    return templates.TemplateResponse(
        request,
        "login.html",
        {"error": error, "usuario_acceso": usuario_acceso},
        status_code=status_code,
    )
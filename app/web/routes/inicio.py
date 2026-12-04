from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse

from app.domain.usuario import Usuario
from app.web.rendering import templates
from app.web.sesion import usuario_actual

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
def inicio(request: Request, usuario: Annotated[Usuario, Depends(usuario_actual)]):
    """Página de inicio, con el nombre de quien entró y el botón para salir."""
    return templates.TemplateResponse(
        request,
        "inicio.html",
        {"titulo": "Nexo Comercial", "usuario": usuario},
    )
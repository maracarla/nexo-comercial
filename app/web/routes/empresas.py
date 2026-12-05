"""Pantalla 1: buscar o agregar una empresa."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse

from app.application import empresas
from app.domain.usuario import Usuario
from app.web.rendering import templates
from app.web.sesion import usuario_actual

router = APIRouter()


@router.get("/empresas", response_class=HTMLResponse)
def buscar_empresas(
    request: Request,
    usuario: Annotated[Usuario, Depends(usuario_actual)],
    q: str = "",
):
    """El buscador. Sin texto, muestra solo el campo; con texto, también los resultados.

    La búsqueda va en la dirección (/empresas?q=alfa), con GET: así se puede volver atrás,
    recargar o guardar el enlace de una búsqueda.
    """
    texto = q.strip()
    return templates.TemplateResponse(
        request,
        "empresas.html",
        {
            "usuario": usuario,
            "seccion": "empresas",
            "q": texto,
            "muy_corto": 0 < len(texto) < empresas.LARGO_MINIMO_BUSQUEDA,
            "buscado": len(texto) >= empresas.LARGO_MINIMO_BUSQUEDA,
            "resultados": empresas.buscar(texto),
        },
    )

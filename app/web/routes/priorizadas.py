"""Pantalla 3: empresas priorizadas (v1, la lista con filtros a mano)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse

from app.application import priorizacion
from app.domain.priorizacion import (
    FRANJA_ALTA,
    FRANJA_BAJA,
    FRANJA_MEDIA,
    FRANJA_SIN_DETERMINAR,
    EmpresaPriorizada,
    formato_toneladas,
)
from app.domain.usuario import Usuario
from app.web.rendering import templates
from app.web.sesion import usuario_actual

router = APIRouter()

# Opciones del filtro de franja: el código viaja en la dirección; la etiqueta es lo que se ve.
_FRANJAS = [
    (FRANJA_ALTA, "Alta"),
    (FRANJA_MEDIA, "Media"),
    (FRANJA_BAJA, "Baja"),
    (FRANJA_SIN_DETERMINAR, "Sin determinar"),
]


@router.get("/priorizadas", response_class=HTMLResponse)
def empresas_priorizadas(
    request: Request,
    usuario: Annotated[Usuario, Depends(usuario_actual)],
    actividad: str = "",
    zona: str = "",
    franja: str = "",
):
    """La lista priorizada, con un bloque por estrato y los filtros a mano.

    Los filtros van en la dirección (/priorizadas?zona=CABA&franja=media), con GET:
    así se puede volver atrás, recargar o guardar el enlace. Solo achican la lista:
    no cambian el orden ni la posición de cada empresa en su estrato.
    """
    lista = priorizacion.lista_priorizada(actividad, zona, franja)
    return templates.TemplateResponse(
        request,
        "priorizadas.html",
        {
            "usuario": usuario,
            "seccion": "priorizadas",
            "lista": lista,
            "bloques": _por_estrato(lista.filas),
            "franjas": _FRANJAS,
            "elegidos": {"actividad": actividad, "zona": zona, "franja": franja},
            "toneladas": formato_toneladas,
        },
    )


def _por_estrato(
    filas: list[EmpresaPriorizada],
) -> list[tuple[str, list[EmpresaPriorizada]]]:
    """Agrupa las filas ya ordenadas en bloques por estrato, sin cambiar el orden.

    No se usa el groupby de Jinja porque ordena los grupos por su cuenta, sin ignorar
    las tildes, y desharía el orden decidido. Es un corte de control: un bloque nuevo
    cada vez que cambia el estrato.
    """
    bloques: list[tuple[str, list[EmpresaPriorizada]]] = []
    estrato_actual = None
    for fila in filas:
        if fila.empresa.estrato_id != estrato_actual:
            estrato_actual = fila.empresa.estrato_id
            bloques.append((f"{fila.empresa.actividad}, {fila.empresa.zona}", []))
        bloques[-1][1].append(fila)
    return bloques
"""Caso de uso de la lista priorizada (pantalla 3, v1)."""

from dataclasses import dataclass

from app.domain.priorizacion import (
    Cortes,
    EmpresaPriorizada,
    clave_alfabetica,
    filtrar,
    priorizar,
)
from app.infrastructure.database import priorizacion
from app.infrastructure.database.connection import get_connection


@dataclass(frozen=True)
class ListaPriorizada:
    """Lo que la pantalla necesita para mostrarse.

    Attributes:
        filas: Las empresas priorizadas, ya filtradas, con su posición original.
        actividades: Las opciones del filtro de actividad, de la lista completa.
        zonas: Las opciones del filtro de zona, de la lista completa.
        total: Cuántas empresas tiene la lista sin filtrar.
        cortes: Los cortes con los que se clasificó, para explicarlos en la pantalla.
    """

    filas: list[EmpresaPriorizada]
    actividades: list[str]
    zonas: list[str]
    total: int
    cortes: Cortes


def lista_priorizada(
    actividad: str | None = None,
    zona: str | None = None,
    franja: str | None = None,
) -> ListaPriorizada:
    """Arma la lista priorizada y le aplica los filtros elegidos.

    Args:
        actividad: Nombre de la actividad, o None o "" para no filtrar.
        zona: Nombre de la zona, o None o "" para no filtrar.
        franja: Código de la franja, o None o "" para no filtrar.

    Returns:
        La lista filtrada, las opciones de los filtros y el total sin filtrar.

    Raises:
        ConfigurationError: Si los cortes de las franjas faltan o no son válidos.
        DatabaseUnavailableError: Si no se pudo conectar con la base.
        DatabaseQueryError: Si falló una consulta.
    """
    with get_connection() as connection:
        # Primero los cortes: si la configuración está mal, falla antes de la consulta pesada.
        cortes = priorizacion.cortes(connection)
        hechos = priorizacion.hechos_por_empresa(connection)

    # Se prioriza la lista completa y después se filtra: así el filtro no cambia la posición.
    completa = priorizar(hechos, cortes)
    return ListaPriorizada(
        filas=filtrar(completa, _sin_filtro(actividad), _sin_filtro(zona), _sin_filtro(franja)),
        # Las opciones salen de la lista completa: elegir una zona no hace desaparecer las otras.
        actividades=sorted({fila.empresa.actividad for fila in completa}, key=clave_alfabetica),
        zonas=sorted({fila.empresa.zona for fila in completa}, key=clave_alfabetica),
        total=len(completa),
        # Los mismos cortes del cálculo: la explicación no puede contradecir la clasificación.
        cortes=cortes,
    )


def _sin_filtro(valor: str | None) -> str | None:
    """El formulario manda "" cuando no se elige nada: eso es "sin filtro" (None)."""
    if valor is None or not valor.strip():
        return None
    return valor.strip()
"""Consultas de las listas de opciones de los formularios: actividades, divisiones y fuentes.

Son catálogos: los usa el alta de empresas y los van a usar otras pantallas.
Cada lista trae solo lo que se puede elegir hoy (activo, o aprobado en el caso de las fuentes).
"""

import psycopg

from app.domain.empresa import Opcion
from app.domain.errors import DatabaseQueryError

_ACTIVIDADES = """
    SELECT id, nombre
    FROM actividad_productiva
    WHERE activo
    ORDER BY nombre
"""

_DIVISIONES = """
    SELECT id, nombre
    FROM division_geografica
    WHERE activo
    ORDER BY nombre
"""

# Fuentes aprobadas Y habilitadas. "activa" sola no alcanza: la base no impide activar una
# fuente sin aprobarla, así que la aprobación se exige acá también (decisión del 05/12).
_FUENTES = """
    SELECT id, nombre
    FROM fuente
    WHERE activa AND aprobada_por IS NOT NULL
    ORDER BY nombre
"""


def actividades(connection: psycopg.Connection) -> list[Opcion]:
    """Devuelve las actividades productivas que se pueden elegir, ordenadas por nombre.

    Args:
        connection: Conexión abierta a la base.

    Returns:
        Las actividades activas.

    Raises:
        DatabaseQueryError: Si falla la consulta.
    """
    return _listar(connection, _ACTIVIDADES, "actividades")


def divisiones(connection: psycopg.Connection) -> list[Opcion]:
    """Devuelve las divisiones geográficas que se pueden elegir, ordenadas por nombre.

    Args:
        connection: Conexión abierta a la base.

    Returns:
        Las divisiones activas.

    Raises:
        DatabaseQueryError: Si falla la consulta.
    """
    return _listar(connection, _DIVISIONES, "divisiones")


def fuentes(connection: psycopg.Connection) -> list[Opcion]:
    """Devuelve las fuentes que se pueden usar en un alta, ordenadas por nombre.

    Args:
        connection: Conexión abierta a la base.

    Returns:
        Las fuentes aprobadas y habilitadas.

    Raises:
        DatabaseQueryError: Si falla la consulta.
    """
    return _listar(connection, _FUENTES, "fuentes")


def _listar(connection: psycopg.Connection, consulta: str, que: str) -> list[Opcion]:
    """Ejecuta una consulta de lista y arma las opciones.

    Traduce el error técnico a uno propio, conservando el original como causa
    (docs/arquitectura.md, sección 5).
    """
    try:
        filas = connection.execute(consulta).fetchall()
    except psycopg.Error as error:
        raise DatabaseQueryError(f"Falló la consulta de {que}.") from error
    return [Opcion(*fila) for fila in filas]
"""Consultas a la base sobre los usuarios de la aplicación."""

import psycopg

from app.domain.errors import DatabaseQueryError
from app.domain.usuario import Usuario

# Datos del usuario con sus roles activos. El hash va al final, solo en la consulta
# del inicio de sesión: el resto de la aplicación nunca lo recibe.
_CONSULTA_POR_USUARIO_ACCESO = """
    SELECT u.id, u.nombre, u.usuario_acceso, u.activo,
           array_remove(array_agg(r.nombre ORDER BY r.nombre), NULL) AS roles,
           u.hash_contrasena
    FROM usuario u
    LEFT JOIN usuario_rol ur ON ur.usuario_id = u.id AND ur.activo
    LEFT JOIN rol r          ON r.id = ur.rol_id AND r.activo
    WHERE u.usuario_acceso = %s
    GROUP BY u.id
"""

_CONSULTA_POR_ID = """
    SELECT u.id, u.nombre, u.usuario_acceso, u.activo,
           array_remove(array_agg(r.nombre ORDER BY r.nombre), NULL) AS roles
    FROM usuario u
    LEFT JOIN usuario_rol ur ON ur.usuario_id = u.id AND ur.activo
    LEFT JOIN rol r          ON r.id = ur.rol_id AND r.activo
    WHERE u.id = %s
    GROUP BY u.id
"""


def buscar_para_inicio_de_sesion(
    connection: psycopg.Connection, usuario_acceso: str
) -> tuple[Usuario, str | None] | None:
    """Busca un usuario por su usuario de acceso, con el hash de su contraseña aparte.

    Args:
        connection: Conexión abierta a la base.
        usuario_acceso: Nombre con el que la persona inicia sesión.

    Returns:
        El usuario y el hash de su contraseña (None si todavía no tiene), o None
        si no existe ningún usuario con ese usuario de acceso.

    Raises:
        DatabaseQueryError: Si falla la consulta.
    """
    fila = _consultar_una_fila(connection, _CONSULTA_POR_USUARIO_ACCESO, usuario_acceso)
    if fila is None:
        return None
    return _armar_usuario(fila[:5]), fila[5]


def buscar_por_id(connection: psycopg.Connection, usuario_id: int) -> Usuario | None:
    """Busca un usuario por su id, sin el hash de su contraseña.

    Args:
        connection: Conexión abierta a la base.
        usuario_id: Identificador en la tabla usuario.

    Returns:
        El usuario, o None si no existe.

    Raises:
        DatabaseQueryError: Si falla la consulta.
    """
    fila = _consultar_una_fila(connection, _CONSULTA_POR_ID, usuario_id)
    if fila is None:
        return None
    return _armar_usuario(fila)


def _consultar_una_fila(connection: psycopg.Connection, consulta: str, parametro) -> tuple | None:
    """Ejecuta una consulta parametrizada y devuelve su única fila, o None si no hay."""
    try:
        return connection.execute(consulta, (parametro,)).fetchone()
    except psycopg.Error as error:
        raise DatabaseQueryError("Falló la consulta de usuarios.") from error


def _armar_usuario(fila: tuple) -> Usuario:
    """Arma un Usuario a partir de las cinco primeras columnas de las consultas."""
    usuario_id, nombre, usuario_acceso, activo, roles = fila
    return Usuario(
        id=usuario_id,
        nombre=nombre,
        usuario_acceso=usuario_acceso,
        activo=activo,
        roles=frozenset(roles),
    )
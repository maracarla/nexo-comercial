"""Reglas del acceso a la aplicación: verificar la contraseña y decidir quién puede entrar."""

import logging

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.domain.usuario import Usuario
from app.infrastructure.database import usuarios
from app.infrastructure.database.connection import get_connection

logger = logging.getLogger(__name__)

_hasher = PasswordHasher()

# Hash de una contraseña que no corresponde a nadie. Se verifica contra él cuando el
# usuario no existe o no tiene contraseña, para que la respuesta tarde lo mismo que
# con un usuario real: así el tiempo no revela qué usuarios existen.
_HASH_DE_RELLENO = _hasher.hash("contraseña de relleno que no corresponde a nadie")


def iniciar_sesion(usuario_acceso: str, contrasena: str) -> Usuario | None:
    """Verifica el usuario y la contraseña de quien quiere iniciar sesión.

    Todos los rechazos devuelven lo mismo (None): usuario inexistente, sin
    contraseña cargada, contraseña incorrecta, inactivo o sin el rol Gerente.
    Así la pantalla muestra un único mensaje y no revela cuál fue el motivo.

    Args:
        usuario_acceso: Lo que la persona escribió como usuario.
        contrasena: Lo que la persona escribió como contraseña.

    Returns:
        El usuario, si puede iniciar sesión, o None en cualquier otro caso.

    Raises:
        DatabaseUnavailableError: Si no se pudo conectar con la base.
        DatabaseQueryError: Si falló la consulta.
    """
    with get_connection() as connection:
        encontrado = usuarios.buscar_para_inicio_de_sesion(connection, usuario_acceso.strip())

    if encontrado is None or encontrado[1] is None:
        _contrasena_correcta(_HASH_DE_RELLENO, contrasena)
        return None

    usuario, hash_contrasena = encontrado
    if not _contrasena_correcta(hash_contrasena, contrasena):
        return None
    if not usuario.puede_entrar():
        return None
    return usuario


def usuario_que_puede_entrar(usuario_id: int) -> Usuario | None:
    """Devuelve el usuario de la sesión, si todavía puede usar la aplicación.

    Se llama en cada pedido protegido: si el usuario se dio de baja o perdió el
    rol Gerente, deja de entrar en el pedido siguiente.

    Args:
        usuario_id: El id guardado en la sesión.

    Returns:
        El usuario, si existe, está activo y tiene el rol Gerente, o None.

    Raises:
        DatabaseUnavailableError: Si no se pudo conectar con la base.
        DatabaseQueryError: Si falló la consulta.
    """
    with get_connection() as connection:
        usuario = usuarios.buscar_por_id(connection, usuario_id)
    if usuario is None or not usuario.puede_entrar():
        return None
    return usuario


def _contrasena_correcta(hash_contrasena: str, contrasena: str) -> bool:
    """Verifica una contraseña contra su hash con Argon2id. Nunca registra ninguno de los dos."""
    try:
        return _hasher.verify(hash_contrasena, contrasena)
    except VerificationError:
        return False
    except InvalidHashError:
        logger.warning("Hay un hash de contraseña con un formato inválido en la base.")
        return False
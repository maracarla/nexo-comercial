import psycopg

from app.config import get_database_url
from app.domain.errors import DatabaseUnavailableError

CONNECT_TIMEOUT_SECONDS = 10


def get_connection() -> psycopg.Connection:
    """Abre una conexión a la base de datos.

    Se usa con ``with``: al salir del bloque confirma los cambios si no hubo
    errores, los deshace si los hubo, y cierra la conexión.

    Returns:
        Una conexión abierta de psycopg.

    Raises:
        ConfigurationError: si falta DATABASE_URL.
        DatabaseUnavailableError: si no se pudo conectar con la base.
    """
    try:
        return psycopg.connect(
            get_database_url(),
            connect_timeout=CONNECT_TIMEOUT_SECONDS,
        )
    except psycopg.OperationalError as error:
        raise DatabaseUnavailableError(
            "No se pudo conectar con la base de datos."
        ) from error
import os

from dotenv import load_dotenv

from app.domain.errors import ConfigurationError

load_dotenv()


def get_database_url() -> str:
    """Devuelve la cadena de conexión a la base, tomada de DATABASE_URL."""
    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        raise ConfigurationError(
            "Falta la variable DATABASE_URL. En desarrollo va en el archivo .env; "
            "en Render, en Environment Variables."
        )
    return database_url





def get_session_secret() -> str:
    """Devuelve la clave secreta que firma la cookie de sesión, tomada de SESSION_SECRET.

    Returns:
        La clave secreta.

    Raises:
        ConfigurationError: Si la variable no está definida o está vacía.
    """
    session_secret = os.getenv("SESSION_SECRET", "").strip()
    if not session_secret:
        raise ConfigurationError(
            "Falta la variable SESSION_SECRET. En desarrollo va en el archivo .env; "
            "en Render, en Environment Variables."
        )
    return session_secret


def is_development() -> bool:
    """Indica si la aplicación corre en desarrollo, según la variable ENTORNO.

    Solo el valor "desarrollo" cuenta como desarrollo. Si la variable falta o tiene
    otro valor, se toma producción: es el lado seguro.

    Returns:
        True si ENTORNO vale "desarrollo", False en cualquier otro caso.
    """
    return os.getenv("ENTORNO", "").strip().lower() == "desarrollo"


def session_cookie_secure() -> bool:
    """Indica si la cookie de sesión lleva Secure, es decir, si solo viaja por HTTPS.

    Está activado siempre en producción. En desarrollo, también, salvo que
    SESSION_COOKIE_SECURE valga "no" (por si el navegador no acepta la cookie
    en http://127.0.0.1).

    Returns:
        True si la cookie tiene que llevar Secure.
    """
    if not is_development():
        return True
    return os.getenv("SESSION_COOKIE_SECURE", "").strip().lower() != "no"
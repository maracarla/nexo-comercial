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
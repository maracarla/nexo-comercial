import logging

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.domain.errors import NexoError
from app.infrastructure.database.connection import get_connection

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/salud")
def salud():
    """Indica que la aplicación está viva. No consulta la base."""
    return {"estado": "ok"}


@router.get("/salud/db")
def salud_db():
    """Indica si la aplicación puede conectarse con la base de datos."""
    try:
        with get_connection() as connection:
            connection.execute("SELECT 1")
    except NexoError:
        logger.exception("Falló el chequeo de la base de datos.")
        return JSONResponse(status_code=503, content={"base": "no disponible"})
    return {"base": "ok"}
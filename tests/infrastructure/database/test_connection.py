import os

import psycopg
import pytest

from app.domain.errors import DatabaseUnavailableError
from app.infrastructure.database.connection import get_connection


def test_base_que_no_responde_lanza_database_unavailable_error(monkeypatch):
    monkeypatch.setenv(
        "DATABASE_URL", "postgresql://prueba:prueba@127.0.0.1:1/prueba"
    )

    with pytest.raises(DatabaseUnavailableError) as error_info:
        get_connection()

    assert isinstance(error_info.value.__cause__, psycopg.OperationalError)


@pytest.mark.integration
def test_conecta_con_la_base_de_desarrollo():
    if not os.getenv("DATABASE_URL"):
        pytest.skip("Sin DATABASE_URL: se saltea la prueba de integración.")

    with get_connection() as connection:
        resultado = connection.execute("SELECT 1").fetchone()

    assert resultado == (1,)    
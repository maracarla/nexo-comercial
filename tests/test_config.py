import pytest

from app.config import get_database_url
from app.domain.errors import ConfigurationError


def test_falta_database_url_lanza_configuration_error(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(ConfigurationError):
        get_database_url()


def test_devuelve_database_url_sin_espacios(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "  postgresql://prueba  \n")

    assert get_database_url() == "postgresql://prueba"        
import pytest


from app.config import (
    get_database_url,
    get_session_secret,
    is_development,
    session_cookie_secure,
)

from app.domain.errors import ConfigurationError


def test_falta_database_url_lanza_configuration_error(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(ConfigurationError):
        get_database_url()


def test_devuelve_database_url_sin_espacios(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "  postgresql://prueba  \n")

    assert get_database_url() == "postgresql://prueba"        



def test_falta_session_secret_lanza_configuration_error(monkeypatch):
    monkeypatch.delenv("SESSION_SECRET", raising=False)

    with pytest.raises(ConfigurationError):
        get_session_secret()


def test_entorno_desarrollo_es_desarrollo(monkeypatch):
    monkeypatch.setenv("ENTORNO", "desarrollo")

    assert is_development()


def test_sin_entorno_se_comporta_como_produccion(monkeypatch):
    monkeypatch.delenv("ENTORNO", raising=False)

    assert not is_development()


def test_en_produccion_la_cookie_siempre_es_secure(monkeypatch):
    monkeypatch.delenv("ENTORNO", raising=False)
    monkeypatch.setenv("SESSION_COOKIE_SECURE", "no")

    assert session_cookie_secure()


def test_en_desarrollo_secure_se_puede_desactivar(monkeypatch):
    monkeypatch.setenv("ENTORNO", "desarrollo")
    monkeypatch.setenv("SESSION_COOKIE_SECURE", "no")

    assert not session_cookie_secure()    
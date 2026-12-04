"""Pruebas de las reglas del acceso, sin base: la base se reemplaza por datos armados acá."""

from contextlib import nullcontext

import pytest
from argon2 import PasswordHasher

from app.application import acceso
from app.domain.usuario import Usuario

# Una contraseña inventada para las pruebas, nunca una real, con su hash.
CONTRASENA = "una contraseña inventada para la prueba"
HASH = PasswordHasher().hash(CONTRASENA)


def _usuario(activo=True, roles=("Gerente",)):
    """Arma un usuario de prueba, activo y Gerente salvo que se indique otra cosa."""
    return Usuario(
        id=1,
        nombre="Gerente 1",
        usuario_acceso="gerente1",
        activo=activo,
        roles=frozenset(roles),
    )


@pytest.fixture
def base_falsa(monkeypatch):
    """Reemplaza la conexión y las consultas de usuarios por datos que carga cada prueba.

    Devuelve un diccionario: "inicio" es lo que devuelve la consulta del inicio de
    sesión, "por_id" lo que devuelve la consulta por id, y "buscado" guarda el
    usuario de acceso con el que se consultó.
    """
    datos = {"inicio": None, "por_id": None, "buscado": None}

    def buscar_para_inicio_de_sesion(connection, usuario_acceso):
        datos["buscado"] = usuario_acceso
        return datos["inicio"]

    monkeypatch.setattr(acceso, "get_connection", lambda: nullcontext())
    monkeypatch.setattr(acceso.usuarios, "buscar_para_inicio_de_sesion", buscar_para_inicio_de_sesion)
    monkeypatch.setattr(acceso.usuarios, "buscar_por_id", lambda connection, usuario_id: datos["por_id"])
    return datos


def test_contrasena_correcta_inicia_sesion(base_falsa):
    base_falsa["inicio"] = (_usuario(), HASH)

    assert acceso.iniciar_sesion("gerente1", CONTRASENA) == _usuario()


def test_contrasena_equivocada_no_inicia_sesion(base_falsa):
    base_falsa["inicio"] = (_usuario(), HASH)

    assert acceso.iniciar_sesion("gerente1", "otra contraseña") is None


def test_usuario_inexistente_no_inicia_sesion(base_falsa):
    base_falsa["inicio"] = None

    assert acceso.iniciar_sesion("no_existe", CONTRASENA) is None


def test_usuario_sin_contrasena_no_inicia_sesion(base_falsa):
    base_falsa["inicio"] = (_usuario(), None)

    assert acceso.iniciar_sesion("gerente1", CONTRASENA) is None


def test_usuario_inactivo_no_inicia_sesion_aunque_la_contrasena_sea_correcta(base_falsa):
    base_falsa["inicio"] = (_usuario(activo=False), HASH)

    assert acceso.iniciar_sesion("gerente1", CONTRASENA) is None


def test_el_usuario_se_busca_sin_espacios_alrededor(base_falsa):
    base_falsa["inicio"] = (_usuario(), HASH)

    acceso.iniciar_sesion("  gerente1 ", CONTRASENA)

    assert base_falsa["buscado"] == "gerente1"


def test_usuario_de_la_sesion_que_puede_entrar(base_falsa):
    base_falsa["por_id"] = _usuario()

    assert acceso.usuario_que_puede_entrar(1) == _usuario()


def test_usuario_de_la_sesion_dado_de_baja_ya_no_entra(base_falsa):
    base_falsa["por_id"] = _usuario(activo=False)

    assert acceso.usuario_que_puede_entrar(1) is None
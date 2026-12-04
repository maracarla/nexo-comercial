"""Pruebas de los dos relojes de la sesión y del control del usuario, sin navegador ni base."""

from types import SimpleNamespace

import pytest

from app.domain.usuario import Usuario
from app.web import sesion

AHORA = 1_000_000.0  # un "ahora" fijo, en segundos
MINUTO = 60
HORA = 60 * MINUTO

USUARIO = Usuario(
    id=1,
    nombre="Gerente 1",
    usuario_acceso="gerente1",
    activo=True,
    roles=frozenset({"Gerente"}),
)


@pytest.fixture(autouse=True)
def reloj_y_usuario(monkeypatch):
    """Fija la hora y reemplaza la consulta: solo el usuario 1 puede entrar.

    autouse=True: se aplica a todas las pruebas de este archivo sin pedirlo.
    """
    monkeypatch.setattr(sesion, "time", SimpleNamespace(time=lambda: AHORA))
    monkeypatch.setattr(
        sesion.acceso,
        "usuario_que_puede_entrar",
        lambda usuario_id: USUARIO if usuario_id == 1 else None,
    )


def _pedido(**datos_de_sesion):
    """Arma un pedido falso con la sesión indicada."""
    return SimpleNamespace(session=dict(datos_de_sesion))


def test_sesion_valida_devuelve_el_usuario_y_renueva_la_ultima_actividad():
    pedido = _pedido(usuario_id=1, inicio=AHORA - HORA, ultima_actividad=AHORA - 10 * MINUTO)

    assert sesion.usuario_actual(pedido) == USUARIO
    assert pedido.session["ultima_actividad"] == AHORA


def test_sin_sesion_pide_iniciar_sesion():
    with pytest.raises(sesion.SesionRequeridaError):
        sesion.usuario_actual(_pedido())


def test_mas_de_30_minutos_sin_actividad_cierra_la_sesion():
    pedido = _pedido(usuario_id=1, inicio=AHORA - HORA, ultima_actividad=AHORA - 31 * MINUTO)

    with pytest.raises(sesion.SesionRequeridaError):
        sesion.usuario_actual(pedido)
    assert pedido.session == {}


def test_mas_de_8_horas_cierra_la_sesion_aunque_haya_actividad():
    pedido = _pedido(usuario_id=1, inicio=AHORA - 9 * HORA, ultima_actividad=AHORA - MINUTO)

    with pytest.raises(sesion.SesionRequeridaError):
        sesion.usuario_actual(pedido)
    assert pedido.session == {}


def test_usuario_que_ya_no_puede_entrar_cierra_la_sesion():
    pedido = _pedido(usuario_id=2, inicio=AHORA - HORA, ultima_actividad=AHORA - MINUTO)

    with pytest.raises(sesion.SesionRequeridaError):
        sesion.usuario_actual(pedido)
    assert pedido.session == {}


def test_abrir_sesion_la_arma_de_cero():
    pedido = _pedido(dato_viejo="no tiene que quedar")

    sesion.abrir_sesion(pedido, USUARIO)

    assert pedido.session == {"usuario_id": 1, "inicio": AHORA, "ultima_actividad": AHORA}
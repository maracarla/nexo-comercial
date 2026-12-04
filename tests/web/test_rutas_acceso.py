"""Pruebas de /login, /logout y las rutas protegidas, con el navegador de mentira de FastAPI."""

import pytest
from fastapi.testclient import TestClient

from app.domain.usuario import Usuario
from app.main import app
from app.web.routes.acceso import MENSAJE_INGRESO_RECHAZADO
from app.web.routes import acceso as rutas_acceso

USUARIO = Usuario(
    id=1,
    nombre="Gerente 1",
    usuario_acceso="gerente1",
    activo=True,
    roles=frozenset({"Gerente"}),
)

DATOS_CORRECTOS = {"usuario_acceso": "gerente1", "contrasena": "correcta"}


@pytest.fixture
def cliente(monkeypatch):
    """Navegador de mentira, sin base: "gerente1" con "correcta" entra, lo demás no.

    Usa https para que guarde la cookie (tiene Secure) y no sigue las redirecciones
    solo, para poder comprobarlas.
    """
    monkeypatch.setattr(
        rutas_acceso.acceso,
        "iniciar_sesion",
        lambda usuario_acceso, contrasena: (
            USUARIO if (usuario_acceso, contrasena) == ("gerente1", "correcta") else None
        ),
    )
    monkeypatch.setattr(
        rutas_acceso.acceso,
        "usuario_que_puede_entrar",
        lambda usuario_id: USUARIO if usuario_id == 1 else None,
    )
    return TestClient(app, base_url="https://testserver", follow_redirects=False)


def test_sin_sesion_el_inicio_lleva_al_formulario(cliente):
    respuesta = cliente.get("/")

    assert respuesta.status_code == 303
    assert respuesta.headers["location"] == "/login"


def test_el_formulario_se_ve_sin_sesion(cliente):
    assert cliente.get("/login").status_code == 200


def test_datos_incorrectos_muestran_el_mensaje_unico(cliente):
    respuesta = cliente.post("/login", data={"usuario_acceso": "gerente1", "contrasena": "mal"})

    assert respuesta.status_code == 401
    assert MENSAJE_INGRESO_RECHAZADO in respuesta.text


def test_datos_correctos_entran_y_la_cookie_tiene_las_tres_protecciones(cliente):
    respuesta = cliente.post("/login", data=DATOS_CORRECTOS)

    assert respuesta.status_code == 303
    assert respuesta.headers["location"] == "/"
    cookie = respuesta.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "secure" in cookie
    assert "samesite=lax" in cookie

    inicio = cliente.get("/")
    assert inicio.status_code == 200
    assert "Gerente 1" in inicio.text


def test_salir_cierra_la_sesion(cliente):
    cliente.post("/login", data=DATOS_CORRECTOS)

    salida = cliente.post("/logout")

    assert salida.status_code == 303
    assert salida.headers["location"] == "/login"
    assert cliente.get("/").status_code == 303


def test_no_se_puede_salir_con_un_enlace(cliente):
    cliente.post("/login", data=DATOS_CORRECTOS)

    assert cliente.get("/logout").status_code == 405
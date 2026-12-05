"""Pruebas de la pantalla del buscador (/empresas), con el navegador de mentira de FastAPI.

Sin base: el inicio de sesión y la búsqueda se reemplazan por datos armados en la prueba.
"""

import pytest
from fastapi.testclient import TestClient

from app.domain.empresa import EmpresaEncontrada
from app.domain.usuario import Usuario
from app.main import app
from app.web.routes import acceso as rutas_acceso
from app.web.routes import empresas as rutas_empresas

USUARIO = Usuario(
    id=1, nombre="Gerente 1", usuario_acceso="gerente1", activo=True, roles=frozenset({"Gerente"})
)

ALFA = EmpresaEncontrada(
    id=7,
    nombre="Panadería Alfa (demo)",
    razon_social="Alfa Sociedad (demo)",
    avance="verificado",
    division="Vicente López",
    actividad="Panadería",
)


@pytest.fixture
def cliente(monkeypatch):
    """Navegador de mentira con la sesión ya iniciada, y una búsqueda que solo conoce "alfa"."""
    monkeypatch.setattr(rutas_acceso.acceso, "iniciar_sesion", lambda usuario_acceso, contrasena: USUARIO)
    monkeypatch.setattr(rutas_acceso.acceso, "usuario_que_puede_entrar", lambda usuario_id: USUARIO)
    monkeypatch.setattr(
        rutas_empresas.empresas,
        "buscar",
        lambda texto: [ALFA] if "alfa" in texto.lower() else [],
    )
    cliente = TestClient(app, base_url="https://testserver", follow_redirects=False)
    cliente.post("/login", data={"usuario_acceso": "gerente1", "contrasena": "cualquiera"})
    return cliente


def test_sin_texto_muestra_solo_el_buscador(cliente):
    respuesta = cliente.get("/empresas")
    assert respuesta.status_code == 200
    assert 'role="search"' in respuesta.text
    assert "encontrada" not in respuesta.text


def test_muestra_los_resultados_con_sus_datos(cliente):
    respuesta = cliente.get("/empresas", params={"q": "alfa"})
    assert "1 empresa encontrada" in respuesta.text
    for dato in ("Panadería Alfa (demo)", "Alfa Sociedad (demo)", "Vicente López", "Verificado"):
        assert dato in respuesta.text


def test_sin_resultados_lo_dice(cliente):
    respuesta = cliente.get("/empresas", params={"q": "zzz"})
    assert "No encontramos empresas para «zzz»." in respuesta.text


def test_una_sola_letra_pide_escribir_mas(cliente):
    respuesta = cliente.get("/empresas", params={"q": "a"})
    assert "Escribí al menos 2 caracteres." in respuesta.text


def test_el_menu_marca_empresas_como_la_pantalla_actual(cliente):
    respuesta = cliente.get("/empresas")
    assert 'aria-current="page"' in respuesta.text


def test_lo_escrito_se_muestra_como_texto_y_nunca_como_codigo(cliente):
    # Si alguien escribe HTML en el buscador, Jinja lo "escapa": se ve como texto y no se ejecuta.
    # Es la protección contra XSS (que un script ajeno corra en la página).
    respuesta = cliente.get("/empresas", params={"q": "<script>alert(1)</script>"})
    assert "<script>alert(1)</script>" not in respuesta.text
    assert "&lt;script&gt;" in respuesta.text

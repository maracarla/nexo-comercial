"""Pruebas de la pantalla del buscador (/empresas), con el navegador de mentira de FastAPI.

Sin base: el inicio de sesión y la búsqueda se reemplazan por datos armados en la prueba.
"""
import re
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.application.empresas import OpcionesAlta, ResultadoAlta
from app.domain.empresa import (
    MENSAJE_CUIT_REPETIDO,
    MENSAJE_SIN_CALLE,
    EmpresaEncontrada,
    Opcion,
)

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


# ---------------------------------------------------------------------------------------------
# Alta manual (/empresas/nueva y POST /empresas)
# ---------------------------------------------------------------------------------------------

# Ids distintos en cada lista (actividades 1 y 2, división 5, fuente 9), para que una prueba que
# busca "la opción 9 elegida" no confunda una fuente con una actividad.
OPCIONES = OpcionesAlta(
    actividades=[Opcion(1, "Panadería"), Opcion(2, "Confitería")],
    divisiones=[Opcion(5, "San Isidro")],
    fuentes=[Opcion(9, "Sitio oficial de la empresa")],
    fuente_por_defecto=9,
)

# Un formulario válido, como lo manda el navegador.
FORMULARIO = {
    "nombre_comercial": "Panadería Gamma",
    "actividad_id": "1",
    "calle": "Calle Ejemplo",
    "numero": "100",
    "division_id": "5",
    "fuente_id": "9",
}


@pytest.fixture
def alta(cliente, monkeypatch):
    """Sobre el navegador con sesión, reemplaza los casos de uso del alta.

    Devuelve un objeto con "resultado" (lo que va a devolver agregar, cada prueba lo puede
    cambiar) y "llamadas" (con qué se llamó a agregar).
    """
    estado = SimpleNamespace(resultado=ResultadoAlta(empresa_id=42, errores=[]), llamadas=[])

    def agregar(campos, adicionales, usuario_id):
        estado.llamadas.append((campos, adicionales, usuario_id))
        return estado.resultado

    casos_de_uso = rutas_empresas.empresas
    monkeypatch.setattr(casos_de_uso, "agregar", agregar)
    monkeypatch.setattr(casos_de_uso, "opciones_del_formulario", lambda usuario_id: OPCIONES)
    monkeypatch.setattr(
        casos_de_uso,
        "nombre_de_empresa",
        lambda empresa_id: "Panadería Gamma" if empresa_id == 42 else None,
    )
    return estado


def _elegida(html: str, valor: str) -> bool:
    """Si la opción con ese valor está elegida (selected) en algún select de la página.

    Se busca con una expresión regular porque la plantilla parte la etiqueta en dos líneas:
    \\s+ acepta cualquier cantidad de espacios y saltos de línea en el medio.
    """
    return re.search(rf'<option value="{valor}"\s+selected', html) is not None


def test_el_formulario_muestra_las_listas_y_propone_la_fuente(cliente, alta):
    respuesta = cliente.get("/empresas/nueva")

    assert respuesta.status_code == 200
    for opcion in ("Panadería", "Confitería", "San Isidro", "Sitio oficial de la empresa"):
        assert opcion in respuesta.text
    assert _elegida(respuesta.text, "9")


def test_desde_el_buscador_llega_el_nombre_cargado(cliente, alta):
    respuesta = cliente.get("/empresas/nueva", params={"nombre": "Panadería Gamma"})

    assert 'value="Panadería Gamma"' in respuesta.text


def test_alta_exitosa_redirige_al_formulario_vacio_con_el_aviso(cliente, alta):
    respuesta = cliente.post("/empresas", data=FORMULARIO)

    assert respuesta.status_code == 303
    assert respuesta.headers["location"] == "/empresas/nueva?agregada=42"
    # Lo que recibió application/: los campos, sin las casillas, y el usuario de la sesión.
    campos, adicionales, usuario_id = alta.llamadas[0]
    assert campos["calle"] == "Calle Ejemplo"
    assert campos["cuit"] == ""  # un campo que no se mandó llega vacío, no falta
    assert adicionales == []
    assert usuario_id == USUARIO.id

    aviso = cliente.get(respuesta.headers["location"])
    assert "✓ Panadería Gamma agregada." in aviso.text


def test_agregada_que_no_es_un_numero_se_ignora(cliente, alta):
    respuesta = cliente.get("/empresas/nueva", params={"agregada": "abc"})

    assert respuesta.status_code == 200
    assert "agregada." not in respuesta.text


def test_con_errores_vuelve_el_formulario_con_lo_escrito(cliente, alta):
    alta.resultado = ResultadoAlta(empresa_id=None, errores=[MENSAJE_SIN_CALLE])

    respuesta = cliente.post("/empresas", data={**FORMULARIO, "calle": ""})

    assert respuesta.status_code == 422
    assert MENSAJE_SIN_CALLE in respuesta.text
    assert 'value="Panadería Gamma"' in respuesta.text
    assert _elegida(respuesta.text, "5")  # la división que se había elegido sigue elegida


def test_cuit_repetido_responde_409(cliente, alta):
    alta.resultado = ResultadoAlta(
        empresa_id=None, errores=[MENSAJE_CUIT_REPETIDO], cuit_repetido=True
    )

    respuesta = cliente.post("/empresas", data={**FORMULARIO, "cuit": "30-00000000-7"})

    assert respuesta.status_code == 409
    assert MENSAJE_CUIT_REPETIDO in respuesta.text
    assert 'value="30-00000000-7"' in respuesta.text  # tal como se escribió, con guiones


def test_las_casillas_llegan_como_lista_y_vuelven_marcadas(cliente, alta):
    alta.resultado = ResultadoAlta(empresa_id=None, errores=[MENSAJE_SIN_CALLE])

    # Una lista en data manda varios valores con el mismo nombre, como las casillas marcadas.
    respuesta = cliente.post("/empresas", data={**FORMULARIO, "adicionales": ["2"]})

    assert alta.llamadas[0][1] == ["2"]
    # [^>]* : cualquier cosa dentro de la misma etiqueta, hasta el >.
    assert re.search(r'id="adicional-2"[^>]*checked', respuesta.text)
    assert not re.search(r'id="adicional-1"[^>]*checked', respuesta.text)


def test_lo_escrito_en_el_alta_se_muestra_como_texto(cliente, alta):
    alta.resultado = ResultadoAlta(empresa_id=None, errores=[MENSAJE_SIN_CALLE])

    respuesta = cliente.post("/empresas", data={**FORMULARIO, "nombre_comercial": "<script>x</script>"})

    assert "<script>x</script>" not in respuesta.text
    assert "&lt;script&gt;" in respuesta.text


def test_el_buscador_siempre_ofrece_agregar(cliente):
    respuesta = cliente.get("/empresas")

    assert 'href="/empresas/nueva"' in respuesta.text


def test_sin_resultados_ofrece_agregar_lo_escrito_codificado(cliente):
    respuesta = cliente.get("/empresas", params={"q": "Pan & Cía"})

    assert "+ Agregar «Pan &amp; Cía»" in respuesta.text  # el texto del botón, escapado
    assert "nombre=Pan%20%26%20C" in respuesta.text      # en la dirección, el & va como %26
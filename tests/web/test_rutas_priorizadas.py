"""Pruebas de la pantalla de empresas priorizadas (/priorizadas), con el navegador de mentira.

Sin base: el inicio de sesión y el caso de uso se reemplazan por datos armados en la prueba.
Las filas se arman con priorizar() de verdad, así que lo que se prueba es la pantalla.
"""

import re
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.application.priorizacion import ListaPriorizada
from app.domain.priorizacion import Cortes, EmpresaPriorizable, priorizar
from app.domain.usuario import Usuario
from app.main import app
from app.web.routes import acceso as rutas_acceso
from app.web.routes import priorizadas as rutas_priorizadas

USUARIO = Usuario(
    id=1, nombre="Gerente 1", usuario_acceso="gerente1", activo=True, roles=frozenset({"Gerente"})
)

FECHA = datetime(2026, 12, 3, 12, 0, tzinfo=timezone.utc)
CORTES = Cortes(alta_desde=Decimal(10), media_desde=Decimal(3))


def _empresa(
    empresa_id: int,
    nombre: str,
    volumen: str | None,
    estrato_id: int,
    actividad: str,
    zona: str,
    en_polo: bool = False,
) -> EmpresaPriorizable:
    """Una fila de prueba, con lo mínimo para la pantalla."""
    return EmpresaPriorizable(
        empresa_id=empresa_id,
        nombre=nombre,
        estrato_id=estrato_id,
        actividad=actividad,
        zona=zona,
        en_polo=en_polo,
        volumen_abastecible=None if volumen is None else Decimal(volumen),
        volumen_sin_determinar=Decimal(0),
        fecha_alta=FECHA,
    )


def _lista(empresas: list[EmpresaPriorizable]) -> ListaPriorizada:
    """Una lista como la que devuelve el caso de uso, sin filtros."""
    filas = priorizar(empresas, CORTES)
    return ListaPriorizada(
        filas=filas,
        actividades=sorted({e.actividad for e in empresas}),
        zonas=sorted({e.zona for e in empresas}),
        total=len(filas),
        cortes=CORTES,
    )

LISTA = _lista(
    [
        _empresa(1, "Panadería Alfa (demo)", "12", 2, "Panadería", "Zona Norte"),
        _empresa(2, "Panadería Beta (demo)", "11", 2, "Panadería", "Zona Norte", en_polo=True),
        _empresa(5, "Panadería Épsilon (demo)", None, 2, "Panadería", "Zona Norte"),
        _empresa(10, "Confitería Kappa (demo)", "6", 6, "Confitería", "CABA"),
    ]
)


@pytest.fixture
def priorizadas(monkeypatch):
    """Reemplaza el caso de uso. "lista" es lo que devuelve (cada prueba la puede cambiar);
    "llamadas", con qué filtros se lo llamó."""
    estado = SimpleNamespace(lista=LISTA, llamadas=[])

    def lista_priorizada(actividad, zona, franja):
        estado.llamadas.append((actividad, zona, franja))
        return estado.lista

    monkeypatch.setattr(rutas_priorizadas.priorizacion, "lista_priorizada", lista_priorizada)
    return estado


@pytest.fixture
def cliente(monkeypatch, priorizadas):
    """Navegador de mentira con la sesión ya iniciada."""
    monkeypatch.setattr(rutas_acceso.acceso, "iniciar_sesion", lambda usuario_acceso, contrasena: USUARIO)
    monkeypatch.setattr(rutas_acceso.acceso, "usuario_que_puede_entrar", lambda usuario_id: USUARIO)
    cliente = TestClient(app, base_url="https://testserver", follow_redirects=False)
    cliente.post("/login", data={"usuario_acceso": "gerente1", "contrasena": "cualquiera"})
    return cliente


def _elegida(html: str, valor: str) -> bool:
    """Si la opción con ese valor está elegida (selected) en algún select de la página."""
    return re.search(rf'<option value="{valor}"\s+selected', html) is not None


def test_muestra_los_estratos_en_orden_con_el_motivo(cliente):
    respuesta = cliente.get("/priorizadas")
    html = respuesta.text

    assert respuesta.status_code == 200
    # CABA antes que Zona Norte (los títulos de los bloques, no las opciones del filtro).
    assert html.index(">Confitería, CABA</h2>") < html.index(">Panadería, Zona Norte</h2>")
    # Beta (alta, en polo) antes que Alfa (alta), y Épsilon (sin determinar) al final.
    assert html.index("Panadería Beta (demo)") < html.index("Panadería Alfa (demo)")
    assert html.index("Panadería Alfa (demo)") < html.index("Panadería Épsilon (demo)")
    # En pantalla, un criterio por línea.
    assert "Prioridad alta<br>En polo industrial<br>Volumen abastecible: 11 t/mes" in html
    assert "Sin datos para calcular el volumen" in html
    # La explicación usa los cortes del cálculo.
    assert "alta, 10 t/mes o más" in html
    assert "media, desde 3 y menos de 10 t/mes" in html
    assert "Mostrando 4 de 4 empresas." in html
    assert "No se sabe a quién compra (t/mes)" in html


def test_los_filtros_llegan_al_caso_de_uso(cliente, priorizadas):
    cliente.get("/priorizadas", params={"zona": "CABA", "franja": "media"})

    # Lo que no se eligió llega vacío: el caso de uso lo trata como "sin filtro".
    assert priorizadas.llamadas[0] == ("", "CABA", "media")


def test_la_opcion_elegida_queda_marcada(cliente):
    respuesta = cliente.get("/priorizadas", params={"franja": "media", "zona": "CABA"})

    assert _elegida(respuesta.text, "media")
    assert _elegida(respuesta.text, "CABA")
    assert not _elegida(respuesta.text, "alta")


def test_sin_filas_por_los_filtros_lo_dice(cliente, priorizadas):
    priorizadas.lista = ListaPriorizada(
        filas=[], actividades=["Panadería"], zonas=["CABA"], total=4, cortes=CORTES
    )

    respuesta = cliente.get("/priorizadas", params={"franja": "alta"})

    assert "Ninguna empresa cumple esos filtros." in respuesta.text
    assert "Mostrando 0 de 4 empresas." in respuesta.text


def test_sin_empresas_verificadas_lo_dice(cliente, priorizadas):
    priorizadas.lista = ListaPriorizada(filas=[], actividades=[], zonas=[], total=0, cortes=CORTES)

    respuesta = cliente.get("/priorizadas")

    assert "Todavía no hay empresas verificadas para priorizar." in respuesta.text


def test_el_menu_marca_priorizadas_como_la_pantalla_actual(cliente):
    respuesta = cliente.get("/priorizadas")

    # \s+ : la plantilla parte el enlace en dos líneas.
    assert re.search(r'aria-current="page"\s+href="/priorizadas"', respuesta.text)


def test_un_nombre_con_html_se_muestra_como_texto(cliente, priorizadas):
    priorizadas.lista = _lista([_empresa(9, "<script>x</script>", "5", 2, "Panadería", "Zona Norte")])

    respuesta = cliente.get("/priorizadas")

    assert "<script>x</script>" not in respuesta.text
    assert "&lt;script&gt;" in respuesta.text
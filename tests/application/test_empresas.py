"""Pruebas del caso de uso del buscador (app/application/empresas.py), sin base de datos.

La conexión y la consulta se reemplazan: la prueba anota con qué datos se llamó a la consulta,
para comprobar qué le llega a la base según lo que escribió la persona.
"""

from contextlib import nullcontext

import pytest

from app.application import empresas


def _reemplazar_base(monkeypatch, directas, parecidas):
    """Reemplaza la base: la consulta devuelve "directas" o "parecidas" según cómo se la llame.

    Devuelve la lista de llamadas a la consulta (texto, digitos, limite, con_parecidos).
    """
    registro = []

    def buscar_falso(connection, texto, digitos, limite, con_parecidos=False):
        registro.append((texto, digitos, limite, con_parecidos))
        return parecidas if con_parecidos else directas

    monkeypatch.setattr(empresas, "get_connection", lambda: nullcontext())
    monkeypatch.setattr(empresas.empresas, "buscar", buscar_falso)
    return registro


@pytest.fixture
def llamadas(monkeypatch):
    """Base reemplazada que no encuentra nada, ni directo ni parecido."""
    return _reemplazar_base(monkeypatch, directas=[], parecidas=[])


@pytest.mark.parametrize("texto", ["", "   ", "a", " b "])
def test_texto_demasiado_corto_no_consulta_la_base(llamadas, texto):
    assert empresas.buscar(texto) == []
    assert llamadas == []


def test_saca_los_espacios_de_los_extremos(llamadas):
    empresas.buscar("  alfa  ")
    assert llamadas[0][0] == "alfa"


def test_con_menos_de_6_numeros_no_busca_por_cuit_ni_telefono(llamadas):
    empresas.buscar("calle 123")
    assert llamadas[0][1] is None


def test_con_6_numeros_o_mas_los_pasa_sin_guiones_ni_espacios(llamadas):
    empresas.buscar("+54 11 0000-0002")
    assert llamadas[0][1] == "541100000002"


def test_pide_como_maximo_el_limite_de_resultados(llamadas):
    empresas.buscar("alfa")
    assert llamadas[0][2] == empresas.LIMITE_RESULTADOS


def test_si_hay_coincidencias_directas_no_busca_parecidas(monkeypatch):
    llamadas = _reemplazar_base(monkeypatch, directas=["directa"], parecidas=["parecida"])
    assert empresas.buscar("Panadería Eta") == ["directa"]
    assert [llamada[3] for llamada in llamadas] == [False]


def test_si_no_hay_coincidencias_directas_busca_parecidas(monkeypatch):
    llamadas = _reemplazar_base(monkeypatch, directas=[], parecidas=["parecida"])
    assert empresas.buscar("panaderia alfa") == ["parecida"]
    assert [llamada[3] for llamada in llamadas] == [False, True]

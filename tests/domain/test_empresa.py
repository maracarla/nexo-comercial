"""Pruebas de las reglas del alta manual de una empresa (app/domain/empresa.py).

Los CUIT de estas pruebas están armados a mano para que su dígito verificador sea el que se
quiere probar, con números que no corresponden a una empresa ni a una persona conocida.
"""

import pytest

from app.domain.empresa import (
    MENSAJE_CUIT_INVALIDO,
    MENSAJE_SIN_NOMBRE,
    cuit_es_valido,
    errores_del_alta,
    normalizar_cuit,
)


@pytest.mark.parametrize(
    "escrito, esperado",
    [
        ("30-00000000-7", "30000000007"),  # con guiones, como se suele escribir
        ("30 00000000 7", "30000000007"),  # con espacios
        ("30000000007", "30000000007"),    # ya limpio
        ("", None),                        # vacío: el CUIT es opcional
        (None, None),
    ],
)
def test_normalizar_cuit_deja_solo_los_numeros(escrito, esperado):
    assert normalizar_cuit(escrito) == esperado


@pytest.mark.parametrize(
    "cuit",
    [
        "30000000007",  # verificador común
        "20000000001",
        "23000000000",  # el cálculo da 11, y el verificador es 0
    ],
)
def test_cuit_con_verificador_correcto_es_valido(cuit):
    assert cuit_es_valido(cuit)


@pytest.mark.parametrize(
    "cuit",
    [
        "30000000008",   # verificador equivocado
        "20800000000",   # el cálculo da 10: ningún verificador es posible
        "3000000000",    # 10 números
        "300000000077",  # 12 números
        "3000000000A",   # una letra
    ],
)
def test_cuit_mal_formado_o_con_verificador_equivocado_no_es_valido(cuit):
    assert not cuit_es_valido(cuit)


def test_alta_con_nombre_y_sin_cuit_no_tiene_errores():
    assert errores_del_alta("Panadería de prueba", None, None) == []


def test_alta_con_solo_la_razon_social_no_tiene_errores():
    assert errores_del_alta(None, "Empresa de Prueba S.A.", None) == []


def test_alta_sin_ningun_nombre_tiene_error():
    assert errores_del_alta("  ", None, None) == [MENSAJE_SIN_NOMBRE]


def test_alta_con_cuit_invalido_tiene_error():
    assert errores_del_alta("Panadería de prueba", None, "30000000008") == [MENSAJE_CUIT_INVALIDO]


def test_alta_sin_nombre_y_con_cuit_invalido_muestra_los_dos_errores():
    assert errores_del_alta(None, None, "30000000008") == [MENSAJE_SIN_NOMBRE, MENSAJE_CUIT_INVALIDO]

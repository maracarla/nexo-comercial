"""Pruebas de las reglas del alta manual de una empresa (app/domain/empresa.py).

Los CUIT de estas pruebas están armados a mano para que su dígito verificador sea el que se
quiere probar, con números que no corresponden a una empresa ni a una persona conocida.
"""

from dataclasses import replace

import pytest

from app.domain.empresa import (
    MENSAJE_ADICIONAL_ES_LA_PRINCIPAL,
    MENSAJE_CUIT_INVALIDO,
    MENSAJE_LOCALES_INVALIDO,
    MENSAJE_OPCION_INVALIDA,
    MENSAJE_SIN_ACTIVIDAD,
    MENSAJE_SIN_CALLE,
    MENSAJE_SIN_DIVISION,
    MENSAJE_SIN_FUENTE,
    MENSAJE_SIN_NOMBRE,
    MENSAJE_SIN_NUMERO,
    MENSAJE_TELEFONO_CORTO,
    DatosAlta,
    cuit_es_valido,
    datos_del_formulario,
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

# ---------------------------------------------------------------------------------------------
# Reglas del alta (errores_del_alta)
# ---------------------------------------------------------------------------------------------

# Un alta completa y válida. Cada prueba cambia solo el campo que quiere probar, con replace().
# Los ids son inventados: estas pruebas no usan la base.
ALTA_VALIDA = DatosAlta(
    nombre_comercial="Panadería de prueba",
    razon_social=None,
    cuit=None,
    actividad_id=1,
    adicionales_ids=(),
    calle="Calle Ejemplo",
    numero="100",
    division_id=1,
    fuente_id=1,
    telefono=None,
    web=None,
    cantidad_locales=None,
)


def test_alta_completa_no_tiene_errores():
    assert errores_del_alta(ALTA_VALIDA) == []


def test_alta_con_solo_la_razon_social_no_tiene_errores():
    alta = replace(ALTA_VALIDA, nombre_comercial=None, razon_social="Empresa de Prueba S.A.")
    assert errores_del_alta(alta) == []


def test_alta_sin_ningun_nombre_tiene_error():
    alta = replace(ALTA_VALIDA, nombre_comercial=None, razon_social=None)
    assert errores_del_alta(alta) == [MENSAJE_SIN_NOMBRE]


# Cada dato obligatorio, de a uno: si falta, aparece su mensaje y ningún otro.
@pytest.mark.parametrize(
    "campo, mensaje",
    [
        ("actividad_id", MENSAJE_SIN_ACTIVIDAD),
        ("calle", MENSAJE_SIN_CALLE),
        ("numero", MENSAJE_SIN_NUMERO),
        ("division_id", MENSAJE_SIN_DIVISION),
        ("fuente_id", MENSAJE_SIN_FUENTE),
    ],
)
def test_falta_un_dato_obligatorio(campo, mensaje):
    alta = replace(ALTA_VALIDA, **{campo: None})
    assert errores_del_alta(alta) == [mensaje]


def test_alta_con_cuit_valido_no_tiene_errores():
    assert errores_del_alta(replace(ALTA_VALIDA, cuit="30000000007")) == []


def test_alta_con_cuit_invalido_tiene_error():
    assert errores_del_alta(replace(ALTA_VALIDA, cuit="30000000008")) == [MENSAJE_CUIT_INVALIDO]


# Se cuentan solo los números: el +, los espacios, los guiones y los paréntesis no suman.
@pytest.mark.parametrize("telefono", ["+54 (11) 0000-0001", "123456"])
def test_telefono_con_6_numeros_o_mas_es_valido(telefono):
    assert errores_del_alta(replace(ALTA_VALIDA, telefono=telefono)) == []


@pytest.mark.parametrize("telefono", ["12345", "+54 11", "(11) - -"])
def test_telefono_con_menos_de_6_numeros_tiene_error(telefono):
    assert errores_del_alta(replace(ALTA_VALIDA, telefono=telefono)) == [MENSAJE_TELEFONO_CORTO]


def test_cantidad_de_locales_positiva_es_valida():
    assert errores_del_alta(replace(ALTA_VALIDA, cantidad_locales=3)) == []


@pytest.mark.parametrize("cantidad", [0, -2])
def test_cantidad_de_locales_cero_o_negativa_tiene_error(cantidad):
    alta = replace(ALTA_VALIDA, cantidad_locales=cantidad)
    assert errores_del_alta(alta) == [MENSAJE_LOCALES_INVALIDO]


def test_otras_actividades_distintas_de_la_principal_son_validas():
    assert errores_del_alta(replace(ALTA_VALIDA, adicionales_ids=(2, 3))) == []


def test_la_principal_no_puede_ser_tambien_adicional():
    # ALTA_VALIDA tiene actividad_id=1.
    alta = replace(ALTA_VALIDA, adicionales_ids=(1, 2))
    assert errores_del_alta(alta) == [MENSAJE_ADICIONAL_ES_LA_PRINCIPAL]


def test_una_adicional_repetida_tiene_error():
    alta = replace(ALTA_VALIDA, adicionales_ids=(2, 2))
    assert errores_del_alta(alta) == [MENSAJE_OPCION_INVALIDA]


def test_formulario_vacio_muestra_todos_los_obligatorios_en_el_orden_de_la_pantalla():
    vacio = DatosAlta(
        nombre_comercial=None, razon_social=None, cuit=None, actividad_id=None,
        adicionales_ids=(), calle=None, numero=None, division_id=None, fuente_id=None,
        telefono=None, web=None, cantidad_locales=None,
    )
    assert errores_del_alta(vacio) == [
        MENSAJE_SIN_NOMBRE,
        MENSAJE_SIN_ACTIVIDAD,
        MENSAJE_SIN_CALLE,
        MENSAJE_SIN_NUMERO,
        MENSAJE_SIN_DIVISION,
        MENSAJE_SIN_FUENTE,
    ]


# ---------------------------------------------------------------------------------------------
# Del texto del formulario a DatosAlta (datos_del_formulario)
# ---------------------------------------------------------------------------------------------


def test_limpia_y_convierte_lo_que_manda_el_formulario():
    campos = {
        "nombre_comercial": "  Panadería de prueba ",
        "razon_social": "",                      # vacío: no informado
        "cuit": "30-00000000-7",                 # con guiones
        "actividad_id": "1",
        "calle": " Calle Ejemplo ",
        "numero": "100",
        "division_id": "1",
        "fuente_id": "1",
        "telefono": "   ",                       # solo espacios: no informado
        "web": " https://example.com ",
        "cantidad_locales": "",
    }
    datos, errores = datos_del_formulario(campos, ["2", "3"])
    assert errores == []
    assert datos == DatosAlta(
        nombre_comercial="Panadería de prueba",
        razon_social=None,
        cuit="30000000007",
        actividad_id=1,
        adicionales_ids=(2, 3),
        calle="Calle Ejemplo",
        numero="100",
        division_id=1,
        fuente_id=1,
        telefono=None,
        web="https://example.com",
        cantidad_locales=None,
    )


def test_un_campo_que_no_llega_cuenta_como_vacio():
    datos, errores = datos_del_formulario({}, [])
    assert errores == []
    assert datos.nombre_comercial is None
    assert datos.actividad_id is None
    assert datos.adicionales_ids == ()


def test_un_id_que_no_es_un_numero_no_se_cae_y_avisa():
    datos, errores = datos_del_formulario({"actividad_id": "abc"}, [])
    assert datos.actividad_id is None
    assert errores == [MENSAJE_OPCION_INVALIDA]


def test_varios_ids_invalidos_dan_un_solo_mensaje():
    _, errores = datos_del_formulario({"actividad_id": "abc", "division_id": "x"}, ["y"])
    assert errores == [MENSAJE_OPCION_INVALIDA]


@pytest.mark.parametrize("cantidad", ["dos", "1.5"])
def test_cantidad_de_locales_que_no_es_un_entero_avisa(cantidad):
    datos, errores = datos_del_formulario({"cantidad_locales": cantidad}, [])
    assert datos.cantidad_locales is None
    assert errores == [MENSAJE_LOCALES_INVALIDO]


def test_las_casillas_repetidas_se_conservan_para_que_las_detecte_la_regla():
    datos, _ = datos_del_formulario({}, ["2", "2"])
    assert datos.adicionales_ids == (2, 2)

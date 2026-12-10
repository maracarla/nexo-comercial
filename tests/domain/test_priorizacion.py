"""Pruebas unitarias de las reglas de la lista priorizada (sin base ni red).

Cada prueba corresponde a una decisión del maestro, sección 11.1, "Pantalla 3, v1".
"""

from datetime import datetime, timezone
from decimal import Decimal

import pytest

from app.domain.errors import ConfigurationError
from app.domain.priorizacion import (
    FRANJA_ALTA,
    FRANJA_BAJA,
    FRANJA_MEDIA,
    FRANJA_SIN_DETERMINAR,
    Cortes,
    EmpresaPriorizable,
    filtrar,
    formato_toneladas,
    franja,
    motivo,
    priorizar,
)

# Los cortes de la demostración (configuracion.priorizacion_franjas).
CORTES = Cortes(alta_desde=Decimal(10), media_desde=Decimal(3))

# 005 cargó todas las empresas en una transacción: misma fecha de alta.
FECHA_DEMO = datetime(2026, 12, 3, 12, 0, tzinfo=timezone.utc)


def _empresa(
    empresa_id: int,
    nombre: str,
    volumen: str | None,
    *,
    en_polo: bool = False,
    sin_determinar: str = "0",
    estrato_id: int = 2,
    actividad: str = "Panadería",
    zona: str = "Zona Norte",
    fecha_alta: datetime = FECHA_DEMO,
) -> EmpresaPriorizable:
    """Arma una fila de prueba. Los volúmenes van como texto para crear Decimal exactos."""
    return EmpresaPriorizable(
        empresa_id=empresa_id,
        nombre=nombre,
        estrato_id=estrato_id,
        actividad=actividad,
        zona=zona,
        en_polo=en_polo,
        volumen_abastecible=None if volumen is None else Decimal(volumen),
        volumen_sin_determinar=Decimal(sin_determinar),
        fecha_alta=fecha_alta,
    )


# --- Cortes ---------------------------------------------------------------


def test_cortes_desde_configuracion_validos() -> None:
    cortes = Cortes.desde_configuracion({"franja_alta_desde": 10, "franja_media_desde": 3})
    assert cortes == CORTES


@pytest.mark.parametrize(
    "valor",
    [
        [],  # no es un objeto JSON
        {"franja_alta_desde": 10},  # falta la media
        {"franja_alta_desde": "10", "franja_media_desde": 3},  # texto
        {"franja_alta_desde": True, "franja_media_desde": 3},  # bool: sería 1
        {"franja_alta_desde": 10, "franja_media_desde": 10},  # media igual a alta
        {"franja_alta_desde": 10, "franja_media_desde": 0},  # media en cero
    ],
)
def test_cortes_invalidos_dan_error_de_configuracion(valor: object) -> None:
    with pytest.raises(ConfigurationError):
        Cortes.desde_configuracion(valor)


# --- Franja ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("volumen", "esperada"),
    [
        (None, FRANJA_SIN_DETERMINAR),
        ("0", FRANJA_BAJA),  # cero conocido: baja, no sin determinar
        ("2.99", FRANJA_BAJA),
        ("3", FRANJA_MEDIA),  # los cortes son "desde"
        ("9.99", FRANJA_MEDIA),
        ("10", FRANJA_ALTA),
    ],
)
def test_franja_segun_los_cortes(volumen: str | None, esperada: str) -> None:
    assert franja(None if volumen is None else Decimal(volumen), CORTES) == esperada


# --- Formato --------------------------------------------------------------


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [
        ("12.0000", "12 t/mes"),
        ("1.5", "1,5 t/mes"),
        ("0.95", "1 t/mes"),
        ("0.15", "0,2 t/mes"),  # medio para arriba, no al par
        ("0.25", "0,3 t/mes"),  # al par daría 0,2
        ("0.04", "<0,1 t/mes"),  # no se confunde con el cero conocido
        ("0", "0 t/mes"),
    ],
)
def test_formato_toneladas(valor: str, esperado: str) -> None:
    assert formato_toneladas(Decimal(valor)) == esperado


# --- Motivo ---------------------------------------------------------------


def test_motivo_con_polo_y_parte_sin_determinar() -> None:
    gamma = _empresa(3, "Gamma", "5", en_polo=True, sin_determinar="2")
    assert motivo(gamma, FRANJA_MEDIA) == (
        "Prioridad media · En polo industrial · Volumen abastecible: 5 t/mes"
        " · Otros 2 t/mes: no se sabe a quién compra"
    )

def test_motivo_sin_polo_ni_parte_sin_determinar() -> None:
    alfa = _empresa(1, "Alfa", "12")
    assert motivo(alfa, FRANJA_ALTA) == "Prioridad alta · Volumen abastecible: 12 t/mes"


def test_motivo_de_empresa_sin_determinar() -> None:
    epsilon = _empresa(5, "Épsilon", None)
    assert motivo(epsilon, FRANJA_SIN_DETERMINAR) == (
        "Prioridad sin determinar · Sin datos para calcular el volumen"
    )




# --- Priorizar ------------------------------------------------------------


def _demo() -> list[EmpresaPriorizable]:
    """Las 10 filas que dio la consulta de los hechos en desarrollo (08/12)."""
    return [
        _empresa(10, "Confitería Kappa (demo)", "6", estrato_id=6, actividad="Confitería", zona="CABA"),
        _empresa(11, "Confitería Lambda (demo)", "1.5", estrato_id=6, actividad="Confitería", zona="CABA"),
        _empresa(1, "Panadería Alfa (demo)", "12"),
        _empresa(2, "Panadería Beta (demo)", "11", en_polo=True),
        _empresa(4, "Panadería Delta (demo)", "0"),
        _empresa(7, "Panadería Eta (demo)", "4"),
        _empresa(3, "Panadería Gamma (demo)", "5", en_polo=True, sin_determinar="2"),
        _empresa(8, "Panadería Theta (demo)", "9"),
        _empresa(6, "Panadería Zeta (demo)", "7"),
        _empresa(5, "Panadería Épsilon (demo)", None),
    ]


def test_priorizar_da_el_orden_documentado_de_la_demo() -> None:
    # Entran al revés: el resultado no puede depender del orden de llegada.
    lista = priorizar(list(reversed(_demo())), CORTES)
    panaderia = [fila.empresa.empresa_id for fila in lista if fila.empresa.estrato_id == 2]
    # B, A, C, H, F, G, D, E (maestro 11.1, "Datos de demostración").
    assert panaderia == [2, 1, 3, 8, 6, 7, 4, 5]


def test_estratos_por_zona_y_actividad_con_posicion_desde_uno() -> None:
    lista = priorizar(_demo(), CORTES)
    # CABA antes que Zona Norte; la posición vuelve a 1    



def test_desempate_fecha_de_alta_mas_reciente_y_despues_id_mayor() -> None:
    reciente = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)
    empresas = [
        _empresa(19, "Misma fecha, id menor", "7"),
        _empresa(20, "Misma fecha, id mayor", "7"),
        _empresa(21, "Más reciente", "7", fecha_alta=reciente),
    ]
    lista = priorizar(empresas, CORTES)
    assert [fila.empresa.empresa_id for fila in lista] == [21, 20, 19]


def test_estratos_se_ordenan_ignorando_las_tildes() -> None:
    empresas = [
        _empresa(30, "En Ensenada", "5", estrato_id=30, zona="Ensenada"),
        _empresa(31, "En Ébano", "5", estrato_id=31, zona="Ébano"),
    ]
    lista = priorizar(empresas, CORTES)
    # "ebano" < "ensenada"; comparando con tilde, la É iría después de la E.
    assert [fila.empresa.zona for fila in lista] == ["Ébano", "Ensenada"]


# --- Filtrar --------------------------------------------------------------


def test_filtrar_por_franja_conserva_el_orden_y_la_posicion() -> None:
    lista = priorizar(_demo(), CORTES)
    medias = filtrar(lista, franja_elegida=FRANJA_MEDIA)
    # Kappa es la 1 de CABA; Gamma sigue siendo la 3 de Zona Norte.
    assert [(fila.empresa.empresa_id, fila.posicion) for fila in medias] == [
        (10, 1),
        (3, 3),
        (8, 4),
        (6, 5),
        (7, 6),
    ]


def test_filtrar_por_actividad_y_zona_combinados() -> None:
    lista = priorizar(_demo(), CORTES)
    norte = filtrar(lista, actividad="Panadería", zona="Zona Norte")
    assert len(norte) == 8
    assert norte[0].empresa.empresa_id == 2  # Beta sigue primera
    assert filtrar(lista) == lista  # sin filtros, la lista entera    
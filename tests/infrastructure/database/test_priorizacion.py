"""Pruebas de integración de las consultas de la lista priorizada.

Corren contra la rama desarrollo (nunca contra producción) y solo leen.
Dependen de los datos de demostración de 005: si se excluyó a Zeta o a Theta
en una prueba a mano, se recupera con reinicio_desarrollo.sql más 005.
"""

from datetime import datetime
from decimal import Decimal

import pytest

from app.domain.priorizacion import Cortes
from app.infrastructure.database import priorizacion
from app.infrastructure.database.connection import get_connection

pytestmark = pytest.mark.integration


def test_hechos_por_empresa_trae_la_demo_con_sus_valores() -> None:
    with get_connection() as connection:
        hechos = priorizacion.hechos_por_empresa(connection)

    # Solo las de la demo: en desarrollo también hay empresas con datos públicos.
    demo = {h.nombre: h for h in hechos if h.nombre.endswith("(demo)")}

    assert set(demo) == {
        "Confitería Kappa (demo)",
        "Confitería Lambda (demo)",
        "Panadería Alfa (demo)",
        "Panadería Beta (demo)",
        "Panadería Gamma (demo)",
        "Panadería Delta (demo)",
        "Panadería Épsilon (demo)",
        "Panadería Zeta (demo)",
        "Panadería Eta (demo)",
        "Panadería Theta (demo)",
    }  # Iota (No contactable) no está

    beta = demo["Panadería Beta (demo)"]
    assert beta.en_polo is True
    assert beta.volumen_abastecible == Decimal("11")

    gamma = demo["Panadería Gamma (demo)"]
    assert gamma.volumen_abastecible == Decimal("5")
    assert gamma.volumen_sin_determinar == Decimal("2")

    assert demo["Panadería Delta (demo)"].volumen_abastecible == Decimal("0")  # cero conocido
    assert demo["Panadería Épsilon (demo)"].volumen_abastecible is None  # sin determinar

    # Los tipos: si el orden de las columnas no coincidiera con el de los campos,
    # acá llegaría un número donde va una fecha.
    assert isinstance(beta.volumen_abastecible, Decimal)
    assert isinstance(beta.fecha_alta, datetime)
    assert beta.fecha_alta.tzinfo is not None


def test_cortes_se_leen_de_la_configuracion() -> None:
    with get_connection() as connection:
        cortes = priorizacion.cortes(connection)

    assert cortes == Cortes(alta_desde=Decimal(10), media_desde=Decimal(3))
"""Pruebas del buscador de empresas contra la base de desarrollo (Neon).

Se marcan integration: corren solo contra la rama desarrollo, nunca contra producción.
Usan las empresas de demostración que carga 005 (todas con "(demo)" en el nombre) y no
modifican nada: solo leen.
"""

import pytest

from app.infrastructure.database import empresas
from app.infrastructure.database.connection import get_connection

# Marca todas las pruebas de este archivo como de integración.
pytestmark = pytest.mark.integration


def _nombres(texto: str, digitos: str | None = None, con_parecidos: bool = False) -> list[str]:
    """Busca y devuelve solo los nombres, para comparar fácil."""
    with get_connection() as connection:
        encontradas = empresas.buscar(
            connection, texto, digitos, limite=20, con_parecidos=con_parecidos
        )
    return [empresa.nombre for empresa in encontradas]


def test_busca_por_una_parte_del_nombre_sin_distinguir_mayusculas():
    nombres = _nombres("alfa")
    # "Alfa" aparece en dos empresas de demostración: la panadería y los panificados.
    assert "Panadería Alfa (demo)" in nombres
    assert "Alfa Panificados SRL (demo)" in nombres


def test_busca_por_los_numeros_de_un_telefono():
    # El teléfono de Panadería Beta es +54 11 0000-0002; se busca escrito de otra forma.
    nombres = _nombres("0000-0002", digitos="00000002")
    assert nombres == ["Panadería Beta (demo)"]


def test_el_nombre_exacto_trae_solo_esa_empresa():
    # Sin parecidos: "Panadería Beta (demo)" no aparece aunque se parezca mucho.
    assert _nombres("Panadería Eta (demo)") == ["Panadería Eta (demo)"]


def test_sin_tilde_no_coincide_directo_pero_si_como_parecido():
    assert _nombres("panaderia alfa") == []
    assert _nombres("panaderia alfa", con_parecidos=True)[0] == "Panadería Alfa (demo)"


def test_texto_sin_coincidencias_no_devuelve_nada():
    assert _nombres("zzz sin coincidencias", con_parecidos=True) == []


def test_un_porcentaje_se_busca_tal_cual_y_no_trae_todas_las_empresas():
    # En ILIKE, % quiere decir "cualquier texto". Sin el escape, traería las 14 empresas.
    assert _nombres("%") == []


def test_cada_resultado_trae_los_datos_para_la_lista():
    with get_connection() as connection:
        encontradas = empresas.buscar(connection, "alfa", None, limite=20)
    alfa = next(e for e in encontradas if e.nombre == "Panadería Alfa (demo)")
    assert alfa.id > 0
    assert alfa.avance in {"identificado", "verificado", "relevado", "descartado"}

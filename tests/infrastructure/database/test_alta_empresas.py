"""Pruebas de las lecturas y escrituras del alta manual contra la base de desarrollo (Neon).

Se marcan integration: corren solo contra la rama desarrollo, nunca contra producción.
Cada prueba trabaja dentro de una transacción que se DESHACE al terminar (ROLLBACK): lo que
da de alta no queda en la base, aunque la prueba falle a la mitad.
"""

from dataclasses import replace

import psycopg
import pytest

from app.domain.empresa import DatosAlta
from app.domain.errors import CuitRepetidoError, DatabaseQueryError
from app.infrastructure.database import empresas, listas
from app.infrastructure.database.connection import get_connection

# Marca todas las pruebas de este archivo como de integración.
pytestmark = pytest.mark.integration

# CUIT con dígito verificador correcto, inventado. 005 no carga CUIT, así que en desarrollo
# ninguna empresa lo tiene.
CUIT_DE_PRUEBA = "30000000007"


@pytest.fixture
def conexion():
    """Una conexión cuya transacción se deshace siempre al terminar la prueba.

    No se usa "with get_connection()": al salir del with, psycopg CONFIRMA los cambios si no
    hubo error. Acá se quiere lo contrario: deshacer siempre.
    """
    connection = get_connection()
    try:
        yield connection
    finally:
        connection.rollback()
        connection.close()


@pytest.fixture
def usuario_id(conexion):
    """El id de gerente1, que carga 004."""
    fila = conexion.execute(
        "SELECT id FROM usuario WHERE usuario_acceso = %s", ("gerente1",)
    ).fetchone()
    return fila[0]


@pytest.fixture
def alta(conexion):
    """Un alta válida, con opciones que existen en la base de desarrollo."""
    actividades = listas.actividades(conexion)
    return DatosAlta(
        nombre_comercial="Panadería de prueba de integración (demo)",
        razon_social=None,
        cuit=None,
        actividad_id=actividades[0].id,
        adicionales_ids=(actividades[1].id,),
        calle="Calle de Prueba",
        numero="123",
        division_id=listas.divisiones(conexion)[0].id,
        fuente_id=listas.fuentes(conexion)[0].id,
        telefono="+54 11 0000-0099",
        web=None,
        cantidad_locales=2,
    )


def _dar_de_alta(conexion, alta: DatosAlta, usuario_id: int) -> int:
    """Hace las escrituras del alta en el orden en que las va a hacer application/.

    Para esta prueba alcanza con un dato controlado (el del teléfono): cuáles se registran
    es responsabilidad de application/, y se prueba ahí.
    """
    criterio_id = empresas.criterio_alta_vigente(conexion)
    empresa_id = empresas.insertar_empresa(conexion, alta, criterio_id)
    empresas.insertar_direccion_propia(conexion, empresa_id, alta)
    empresas.insertar_actividad(conexion, empresa_id, alta.actividad_id, True, None)
    for adicional_id in alta.adicionales_ids:
        empresas.insertar_actividad(conexion, empresa_id, adicional_id, False, alta.fuente_id)
    medio_id = empresas.insertar_medio(conexion, empresa_id, "telefono", alta.telefono)
    empresas.insertar_dato_controlado_de_alta(
        conexion, "medio", medio_id, "valor", alta.telefono, alta.fuente_id, usuario_id
    )
    empresas.auditar_alta_empresa(conexion, usuario_id, empresa_id)
    return empresa_id


# ---------------------------------------------------------------------------------------------
# Lecturas
# ---------------------------------------------------------------------------------------------


def test_las_listas_traen_las_opciones_de_la_carga_inicial(conexion):
    nombres = [opcion.nombre for opcion in listas.actividades(conexion)]
    assert nombres == ["Chocolatería", "Confitería", "Panadería"]
    assert len(listas.divisiones(conexion)) == 28
    assert len(listas.fuentes(conexion)) == 5


def test_hay_un_criterio_de_alta_vigente(conexion):
    assert empresas.criterio_alta_vigente(conexion) is not None


def test_lo_que_existe_esta_vigente_y_lo_inventado_no(conexion, alta):
    assert empresas.fuente_vigente(conexion, alta.fuente_id)
    assert not empresas.fuente_vigente(conexion, -1)
    assert empresas.division_vigente(conexion, alta.division_id) is not None
    assert empresas.division_vigente(conexion, -1) is None

    pedidas = [alta.actividad_id, *alta.adicionales_ids]
    assert empresas.actividades_vigentes(conexion, pedidas + [-1]) == set(pedidas)
    # La lista vacía: es el caso del ::int[] en la consulta.
    assert empresas.actividades_vigentes(conexion, []) == set()


# ---------------------------------------------------------------------------------------------
# Escrituras
# ---------------------------------------------------------------------------------------------


def test_el_alta_deja_la_empresa_identificada_y_el_dato_pendiente_con_su_auditoria(
    conexion, alta, usuario_id
):
    empresa_id = _dar_de_alta(conexion, alta, usuario_id)

    avance, origen = conexion.execute(
        "SELECT avance, origen_alta FROM empresa WHERE id = %s", (empresa_id,)
    ).fetchone()
    assert (avance, origen) == ("identificado", "manual")
    assert empresas.nombre_de_empresa(conexion, empresa_id) == alta.nombre_comercial

    estado, valor = conexion.execute(
        """
        SELECT d.estado, d.valor
        FROM dato_controlado d
        JOIN medio_contacto m ON m.id = d.entidad_id
        WHERE d.entidad = 'medio' AND m.empresa_id = %s
        """,
        (empresa_id,),
    ).fetchone()
    assert (estado, valor) == ("pendiente", alta.telefono)

    # Las dos últimas filas de auditoría de este usuario son las de este alta: la del dato
    # controlado y la de la empresa (las de esta transacción tienen los ids más altos).
    entidades = conexion.execute(
        "SELECT entidad FROM auditoria WHERE usuario_id = %s AND accion = 'alta' "
        "ORDER BY id DESC LIMIT 2",
        (usuario_id,),
    ).fetchall()
    assert sorted(fila[0] for fila in entidades) == ["dato_controlado", "empresa"]


def test_la_ultima_fuente_es_la_del_ultimo_alta_del_usuario(conexion, alta, usuario_id):
    _dar_de_alta(conexion, alta, usuario_id)
    assert empresas.ultima_fuente_del_usuario(conexion, usuario_id) == alta.fuente_id


def test_la_base_rechaza_una_adicional_sin_fuente(conexion, alta):
    empresa_id = empresas.insertar_empresa(conexion, alta, empresas.criterio_alta_vigente(conexion))

    with pytest.raises(DatabaseQueryError) as error_info:
        empresas.insertar_actividad(conexion, empresa_id, alta.adicionales_ids[0], False, None)

    # La causa original es la regla de 006, no otro error.
    assert isinstance(error_info.value.__cause__, psycopg.errors.CheckViolation)


def test_un_cuit_repetido_da_cuit_repetido_error(conexion, alta):
    criterio_id = empresas.criterio_alta_vigente(conexion)
    con_cuit = replace(alta, cuit=CUIT_DE_PRUEBA)
    empresas.insertar_empresa(conexion, con_cuit, criterio_id)

    with pytest.raises(CuitRepetidoError):
        empresas.insertar_empresa(
            conexion, replace(con_cuit, nombre_comercial="Otra panadería (demo)"), criterio_id
        )
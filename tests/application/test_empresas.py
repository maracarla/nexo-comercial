"""Pruebas del caso de uso del buscador (app/application/empresas.py), sin base de datos.

La conexión y la consulta se reemplazan: la prueba anota con qué datos se llamó a la consulta,
para comprobar qué le llega a la base según lo que escribió la persona.
"""

from contextlib import nullcontext

import pytest

from app.application import empresas
from app.domain.empresa import (
    MENSAJE_CUIT_REPETIDO,
    MENSAJE_OPCION_INVALIDA,
    MENSAJE_SIN_NOMBRE,
    Opcion,
)
from app.domain.errors import ConfigurationError, CuitRepetidoError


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


# ---------------------------------------------------------------------------------------------
# Alta manual (agregar y opciones_del_formulario), sin base
# ---------------------------------------------------------------------------------------------

USUARIO_ID = 7

# Un formulario válido, como lo manda el navegador: todo es texto. Los ids son inventados.
CAMPOS = {
    "nombre_comercial": "Panadería de prueba",
    "actividad_id": "1",
    "calle": "Calle Ejemplo",
    "numero": "100",
    "division_id": "5",
    "fuente_id": "2",
    "telefono": "+54 11 0000-0099",
}


class _BaseFalsa:
    """Reemplaza lo que el alta usa de infrastructure/.

    Anota cada escritura en "escrituras", en orden, con los datos que le importan a la prueba.
    Las lecturas devuelven lo que configure cada prueba; por defecto, todo está vigente.
    """

    def __init__(self):
        self.escrituras = []
        self.division = "San Isidro"
        self.fuente_ok = True
        self.actividades_inactivas = set()
        self.criterio = 1
        self.cuit_repetido = False
        self._ultimo_id = 100

    def nuevo_id(self):
        """Un id inventado, distinto en cada escritura (como el que genera la base)."""
        self._ultimo_id += 1
        return self._ultimo_id

    def de_tipo(self, tipo):
        """Las escrituras de un tipo: "empresa", "direccion", "actividad", "medio", "dato"..."""
        return [escritura for escritura in self.escrituras if escritura[0] == tipo]


@pytest.fixture
def base(monkeypatch):
    """Base falsa: reemplaza la conexión y las funciones de infrastructure/ que usa el alta."""
    falsa = _BaseFalsa()
    # El módulo de infrastructure/ tal como lo importa application/ ("empresas.empresas").
    infra = empresas.empresas

    # Mismos nombres de parámetros que las funciones reales: application/ pasa algunos por
    # nombre (principal=..., fuente_id=...), y con otros nombres la prueba fallaría.
    def insertar_empresa(connection, datos, criterio_id):
        if falsa.cuit_repetido:
            raise CuitRepetidoError("Ya existe una empresa con ese CUIT.")
        falsa.escrituras.append(("empresa", datos.nombre_comercial, criterio_id))
        return falsa.nuevo_id()

    def insertar_direccion_propia(connection, empresa_id, datos):
        falsa.escrituras.append(("direccion", datos.calle, datos.numero))
        return falsa.nuevo_id()

    def insertar_actividad(connection, empresa_id, actividad_id, principal, fuente_id):
        falsa.escrituras.append(("actividad", actividad_id, principal, fuente_id))

    def insertar_medio(connection, empresa_id, tipo, valor):
        falsa.escrituras.append(("medio", tipo, valor))
        return falsa.nuevo_id()

    def insertar_dato_controlado_de_alta(
        connection, entidad, entidad_id, campo, valor, fuente_id, usuario_id
    ):
        falsa.escrituras.append(("dato", entidad, campo, valor, fuente_id, usuario_id))
        return falsa.nuevo_id()

    def auditar_alta_empresa(connection, usuario_id, empresa_id):
        falsa.escrituras.append(("auditoria_empresa", usuario_id))

    monkeypatch.setattr(empresas, "get_connection", lambda: nullcontext())
    monkeypatch.setattr(infra, "division_vigente", lambda connection, division_id: falsa.division)
    monkeypatch.setattr(infra, "fuente_vigente", lambda connection, fuente_id: falsa.fuente_ok)
    monkeypatch.setattr(
        infra,
        "actividades_vigentes",
        lambda connection, ids: set(ids) - falsa.actividades_inactivas,
    )
    monkeypatch.setattr(infra, "criterio_alta_vigente", lambda connection: falsa.criterio)
    for funcion in (
        insertar_empresa,
        insertar_direccion_propia,
        insertar_actividad,
        insertar_medio,
        insertar_dato_controlado_de_alta,
        auditar_alta_empresa,
    ):
        # funcion.__name__ es el nombre de la función ("insertar_empresa"...): reemplaza la real.
        monkeypatch.setattr(infra, funcion.__name__, funcion)
    return falsa


def test_alta_valida_crea_la_empresa_con_sus_datos_controlados(base):
    resultado = empresas.agregar(CAMPOS, [], USUARIO_ID)

    assert resultado.errores == []
    assert resultado.empresa_id is not None
    assert base.escrituras[0] == ("empresa", "Panadería de prueba", 1)
    assert ("auditoria_empresa", USUARIO_ID) in base.escrituras
    assert base.de_tipo("direccion") == [("direccion", "Calle Ejemplo", "100")]
    assert base.de_tipo("medio") == [("medio", "telefono", "+54 11 0000-0099")]
    # Los cuatro datos controlados del alta, con la fuente elegida (2) y quien carga.
    assert base.de_tipo("dato") == [
        ("dato", "empresa", "existencia", "existe", 2, USUARIO_ID),
        ("dato", "empresa", "actividad_productiva", "1", 2, USUARIO_ID),
        ("dato", "direccion", "direccion_propia", "Calle Ejemplo 100, San Isidro", 2, USUARIO_ID),
        ("dato", "medio", "valor", "+54 11 0000-0099", 2, USUARIO_ID),
    ]


def test_las_adicionales_llevan_la_fuente_y_no_tienen_dato_controlado(base):
    empresas.agregar(CAMPOS, ["3"], USUARIO_ID)

    # La principal sin fuente (su procedencia está en dato_controlado); la adicional, con la 2.
    assert base.de_tipo("actividad") == [("actividad", 1, True, None), ("actividad", 3, False, 2)]
    campos = [dato[2] for dato in base.de_tipo("dato")]
    assert campos.count("actividad_productiva") == 1


def test_sin_telefono_ni_web_no_hay_medios(base):
    empresas.agregar({**CAMPOS, "telefono": ""}, [], USUARIO_ID)

    assert base.de_tipo("medio") == []
    assert len(base.de_tipo("dato")) == 3  # existencia, actividad y dirección


def test_la_web_se_guarda_sin_espacios_en_los_extremos(base):
    empresas.agregar({**CAMPOS, "web": "  https://example.com  "}, [], USUARIO_ID)

    assert ("medio", "web", "https://example.com") in base.de_tipo("medio")


def test_con_errores_en_el_formulario_no_se_conecta_a_la_base(monkeypatch):
    def no_conectar():
        pytest.fail("Con errores en el formulario no se tenía que abrir una conexión.")

    monkeypatch.setattr(empresas, "get_connection", no_conectar)

    resultado = empresas.agregar({**CAMPOS, "nombre_comercial": ""}, [], USUARIO_ID)

    assert resultado == empresas.ResultadoAlta(empresa_id=None, errores=[MENSAJE_SIN_NOMBRE])


def test_un_mismo_mensaje_aparece_una_sola_vez(base):
    # "x" no es un número (error de conversión) y "2" repetida (error de regla):
    # los dos dan el mismo mensaje, que se muestra una vez.
    resultado = empresas.agregar(CAMPOS, ["x", "2", "2"], USUARIO_ID)

    assert resultado.errores == [MENSAJE_OPCION_INVALIDA]
    assert base.escrituras == []


@pytest.mark.parametrize("que_cambio", ["fuente", "division", "actividad"])
def test_una_opcion_que_ya_no_esta_vigente_no_escribe_nada(base, que_cambio):
    if que_cambio == "fuente":
        base.fuente_ok = False
    elif que_cambio == "division":
        base.division = None
    else:
        base.actividades_inactivas = {3}

    resultado = empresas.agregar(CAMPOS, ["3"], USUARIO_ID)

    assert resultado == empresas.ResultadoAlta(empresa_id=None, errores=[MENSAJE_OPCION_INVALIDA])
    assert base.escrituras == []


def test_cuit_repetido_devuelve_el_resultado_de_cuit_repetido(base):
    base.cuit_repetido = True

    resultado = empresas.agregar({**CAMPOS, "cuit": "30-00000000-7"}, [], USUARIO_ID)

    assert resultado == empresas.ResultadoAlta(
        empresa_id=None, errores=[MENSAJE_CUIT_REPETIDO], cuit_repetido=True
    )


def test_sin_criterio_de_alta_vigente_es_un_error_de_configuracion(base):
    base.criterio = None

    with pytest.raises(ConfigurationError):
        empresas.agregar(CAMPOS, [], USUARIO_ID)
    assert base.escrituras == []


@pytest.mark.parametrize(
    "ultima, esperada",
    [
        (2, 2),        # la última fuente sigue aprobada: se propone
        (9, None),     # la última fuente ya no está en la lista: no se propone
        (None, None),  # el usuario nunca dio de alta una empresa
    ],
)
def test_la_fuente_por_defecto_es_la_ultima_solo_si_sigue_en_la_lista(monkeypatch, ultima, esperada):
    fuentes = [Opcion(1, "Google Maps"), Opcion(2, "Sitio oficial de la empresa")]
    monkeypatch.setattr(empresas, "get_connection", lambda: nullcontext())
    monkeypatch.setattr(empresas.listas, "fuentes", lambda connection: fuentes)
    monkeypatch.setattr(empresas.listas, "actividades", lambda connection: [])
    monkeypatch.setattr(empresas.listas, "divisiones", lambda connection: [])
    monkeypatch.setattr(
        empresas.empresas, "ultima_fuente_del_usuario", lambda connection, usuario_id: ultima
    )

    assert empresas.opciones_del_formulario(USUARIO_ID).fuente_por_defecto == esperada
"""Casos de uso de las empresas (pantalla 1: buscar o agregar)."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from app.domain.empresa import (
    MENSAJE_CUIT_REPETIDO,
    MENSAJE_OPCION_INVALIDA,
    EmpresaEncontrada,
    Opcion,
    datos_del_formulario,
    errores_del_alta,
)
from app.domain.errors import ConfigurationError, CuitRepetidoError
from app.infrastructure.database import empresas, listas
from app.infrastructure.database.connection import get_connection

# Con menos caracteres no se busca: una sola letra traería casi todas las empresas.
LARGO_MINIMO_BUSQUEDA = 2

# Desde cuántos números se busca también por CUIT y por teléfono.
MINIMO_DIGITOS = 6

# Cuántos resultados se muestran como máximo. Si no está la buscada, se escribe algo más preciso.
LIMITE_RESULTADOS = 20


def buscar(texto: str) -> list[EmpresaEncontrada]:
    """Busca empresas por nombre, calle, CUIT o teléfono, a partir de lo que escribió la persona.

    Args:
        texto: Lo que se escribió en el buscador, tal cual.

    Primero busca coincidencias directas; si no hay ninguna, busca nombres parecidos.

    Returns:
        Las empresas encontradas, de la más parecida a la menos parecida. Una lista vacía
        si el texto es demasiado corto (ver LARGO_MINIMO_BUSQUEDA).

    Raises:
        DatabaseUnavailableError: Si no se pudo conectar con la base.
        DatabaseQueryError: Si falló la consulta.
    """
    texto = texto.strip()
    if len(texto) < LARGO_MINIMO_BUSQUEDA:
        return []

    # Los números del texto, sin guiones ni espacios: "+54 11 0000-0002" pasa a "541100000002".
    digitos = "".join(caracter for caracter in texto if caracter.isdigit())

    digitos = digitos if len(digitos) >= MINIMO_DIGITOS else None

    with get_connection() as connection:
        # Primero, las coincidencias directas: el nombre o la calle contienen el texto,
        # o el CUIT o un teléfono tienen esos números.
        encontradas = empresas.buscar(connection, texto, digitos, LIMITE_RESULTADOS)
        if encontradas:
            return encontradas
        # Plan B, solo si no hubo ninguna: los nombres parecidos, para los errores de tipeo
        # o las tildes de menos ("panaderia alfa" encuentra "Panadería Alfa").
        return empresas.buscar(
            connection, texto, digitos, LIMITE_RESULTADOS, con_parecidos=True
        )


# ---------------------------------------------------------------------------------------------
# Alta manual (pantalla 1, parte 2)
# ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class OpcionesAlta:
    """Lo que el formulario de alta necesita para mostrarse.

    Attributes:
        actividades: Las actividades que se pueden elegir (principal y otras).
        divisiones: Las divisiones que se pueden elegir.
        fuentes: Las fuentes aprobadas y habilitadas.
        fuente_por_defecto: La fuente que se propone, o None para "Elegí una fuente".
    """

    actividades: list[Opcion]
    divisiones: list[Opcion]
    fuentes: list[Opcion]
    fuente_por_defecto: int | None


@dataclass(frozen=True)
class ResultadoAlta:
    """Cómo terminó un intento de alta. Es una sola de estas tres cosas:

    - Se creó: empresa_id tiene el id y errores está vacío.
    - Hay errores en el formulario: empresa_id es None y errores dice cuáles.
    - El CUIT ya existe: además, cuit_repetido es True (la pantalla responde 409, no 422).

    Attributes:
        empresa_id: El id de la empresa nueva, o None si no se creó.
        errores: Los mensajes para mostrar arriba del formulario.
        cuit_repetido: Si no se creó porque ya existe una empresa con ese CUIT.
    """

    empresa_id: int | None
    errores: list[str]
    cuit_repetido: bool = False


def opciones_del_formulario(usuario_id: int) -> OpcionesAlta:
    """Lee las listas del formulario y la fuente que se propone por defecto.

    Args:
        usuario_id: Quién está cargando: se le propone la fuente de su último alta.

    Returns:
        Las listas y la fuente por defecto.

    Raises:
        DatabaseUnavailableError: Si no se pudo conectar con la base.
        DatabaseQueryError: Si falló alguna consulta.
    """
    with get_connection() as connection:
        fuentes = listas.fuentes(connection)
        ultima = empresas.ultima_fuente_del_usuario(connection, usuario_id)
        return OpcionesAlta(
            actividades=listas.actividades(connection),
            divisiones=listas.divisiones(connection),
            fuentes=fuentes,
            # La última fuente usada se propone solo si hoy se puede elegir: si después se
            # desaprobó, no aparece en la lista y no tiene sentido proponerla.
            fuente_por_defecto=ultima if any(fuente.id == ultima for fuente in fuentes) else None,
        )


def nombre_de_empresa(empresa_id: int) -> str | None:
    """Devuelve el nombre con el que se muestra una empresa (para el aviso después del alta).

    Args:
        empresa_id: Identificador de la empresa.

    Returns:
        El nombre, o None si no existe.

    Raises:
        DatabaseUnavailableError: Si no se pudo conectar con la base.
        DatabaseQueryError: Si falló la consulta.
    """
    with get_connection() as connection:
        return empresas.nombre_de_empresa(connection, empresa_id)


# Códigos de los datos controlados del alta. Es la convención del 03/12 (maestro, sección 11.1),
# la misma que usa 005: (entidad, campo) de dato_controlado. Qué datos del alta son controlados
# lo decide esta capa: infrastructure/ solo los escribe.
_ENTIDAD_EMPRESA = "empresa"
_ENTIDAD_DIRECCION = "direccion"
_ENTIDAD_MEDIO = "medio"
_CAMPO_EXISTENCIA = "existencia"
_VALOR_EXISTE = "existe"
_CAMPO_ACTIVIDAD = "actividad_productiva"
_CAMPO_DIRECCION_PROPIA = "direccion_propia"
_CAMPO_MEDIO = "valor"

# Tipos de medio de contacto que carga el alta (los códigos del CHECK de medio_contacto).
_TIPO_TELEFONO = "telefono"
_TIPO_WEB = "web"


def agregar(
    campos: Mapping[str, str], adicionales: Sequence[str], usuario_id: int
) -> ResultadoAlta:
    """Da de alta una empresa a mano, con todo lo que se cargó, en una sola transacción.

    Se crea todo o nada: la empresa, su dirección, sus actividades, sus medios, los datos
    controlados (todos pendientes) y la auditoría.

    Args:
        campos: Los campos del formulario, tal como llegaron (ver datos_del_formulario).
        adicionales: Los valores de las casillas de otras actividades.
        usuario_id: Quién da de alta la empresa.

    Returns:
        El resultado: la empresa creada, los errores del formulario o el CUIT repetido.

    Raises:
        ConfigurationError: Si no hay un criterio de alta vigente.
        DatabaseUnavailableError: Si no se pudo conectar con la base.
        DatabaseQueryError: Si falló una consulta por un motivo técnico.
    """
    # 1. Sin la base: convertir y revisar las reglas. dict.fromkeys saca los mensajes
    #    repetidos y conserva el orden (como un SELECT DISTINCT que respeta el orden).
    datos, errores = datos_del_formulario(campos, adicionales)
    errores = list(dict.fromkeys(errores + errores_del_alta(datos)))
    if errores:
        return ResultadoAlta(empresa_id=None, errores=errores)

    # El try va POR FUERA del with: si el CUIT está repetido, el error sale primero del with,
    # que deshace la transacción, y recién después se atrapa.
    try:
        with get_connection() as connection:
            # 2. Lo elegido sigue vigente, y queda bloqueado contra cambios hasta el COMMIT.
            elegidas = [datos.actividad_id, *datos.adicionales_ids]
            division = empresas.division_vigente(connection, datos.division_id)
            if (
                division is None
                or not empresas.fuente_vigente(connection, datos.fuente_id)
                or empresas.actividades_vigentes(connection, elegidas) != set(elegidas)
            ):
                # Solo hubo SELECT: al salir del with no se escribe nada.
                return ResultadoAlta(empresa_id=None, errores=[MENSAJE_OPCION_INVALIDA])

            # 3. El criterio con el que entra la empresa.
            criterio_id = empresas.criterio_alta_vigente(connection)
            if criterio_id is None:
                raise ConfigurationError(
                    "No hay un criterio de alta vigente: revisar los datos iniciales (004)."
                )

            # 4. Las escrituras.
            empresa_id = _escribir_alta(connection, datos, division, criterio_id, usuario_id)
        # 5. Al salir del with sin errores, psycopg confirmó todo junto.
    except CuitRepetidoError:
        return ResultadoAlta(empresa_id=None, errores=[MENSAJE_CUIT_REPETIDO], cuit_repetido=True)

    return ResultadoAlta(empresa_id=empresa_id, errores=[])


def _escribir_alta(connection, datos, division: str, criterio_id: int, usuario_id: int) -> int:
    """Las escrituras del alta, en orden. Corre dentro de la transacción de agregar().

    Args:
        connection: La conexión de la transacción del alta.
        datos: Lo cargado, ya validado (DatosAlta).
        division: El nombre de la división, leído al comprobarla.
        criterio_id: El criterio de alta vigente.
        usuario_id: Quién da de alta la empresa.

    Returns:
        El id de la empresa nueva.
    """
    fuente_id = datos.fuente_id

    def dato_controlado(entidad: str, entidad_id: int, campo: str, valor: str) -> None:
        # Todos los datos del alta tienen la misma fuente y el mismo usuario: solo cambia qué dato es.
        empresas.insertar_dato_controlado_de_alta(
            connection, entidad, entidad_id, campo, valor, fuente_id, usuario_id
        )

    # La empresa y su auditoría (la fila que después lee "la última fuente usada").
    empresa_id = empresas.insertar_empresa(connection, datos, criterio_id)
    empresas.auditar_alta_empresa(connection, usuario_id, empresa_id)

    # Existencia y actividad principal: los dos datos controlados de la empresa.
    dato_controlado(_ENTIDAD_EMPRESA, empresa_id, _CAMPO_EXISTENCIA, _VALOR_EXISTE)
    empresas.insertar_actividad(connection, empresa_id, datos.actividad_id, principal=True, fuente_id=None)
    dato_controlado(_ENTIDAD_EMPRESA, empresa_id, _CAMPO_ACTIVIDAD, str(datos.actividad_id))

    # Otras actividades: con su fuente y sin dato controlado (no se verifican en esta etapa).
    for adicional_id in datos.adicionales_ids:
        empresas.insertar_actividad(
            connection, empresa_id, adicional_id, principal=False, fuente_id=fuente_id
        )

    # Dirección propia, con el formato de 005: "{calle} {número}, {división}".
    direccion_id = empresas.insertar_direccion_propia(connection, empresa_id, datos)
    dato_controlado(
        _ENTIDAD_DIRECCION,
        direccion_id,
        _CAMPO_DIRECCION_PROPIA,
        f"{datos.calle} {datos.numero}, {division}",
    )

    # Medios generales, solo los que se cargaron: cada uno con su dato controlado.
    for tipo, valor in ((_TIPO_TELEFONO, datos.telefono), (_TIPO_WEB, datos.web)):
        if valor is not None:
            medio_id = empresas.insertar_medio(connection, empresa_id, tipo, valor)
            dato_controlado(_ENTIDAD_MEDIO, medio_id, _CAMPO_MEDIO, valor)

    return empresa_id    
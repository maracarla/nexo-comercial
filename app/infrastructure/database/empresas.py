"""Consultas a la base sobre las empresas (pantalla 1: buscar o agregar)."""

import psycopg

from app.domain.empresa import DatosAlta, EmpresaEncontrada
from app.domain.errors import CuitRepetidoError, DatabaseQueryError

# Búsqueda del buscador. Una empresa aparece si coincide por cualquiera de estos caminos:
#   - el nombre comercial o la razón social CONTIENE el texto (ILIKE, sin distinguir mayúsculas);
#   - la calle de su dirección propia contiene el texto;
#   - el CUIT es igual a los números escritos, o un teléfono o WhatsApp los contiene.
#     Estos dos solo se usan si se escribieron al menos 6 números (si no, digitos llega NULL),
#     para que "11" no traiga todas las empresas con un teléfono de Buenos Aires;
#   - solo si se pide (con_parecidos), el nombre es PARECIDO al texto: similarity de pg_trgm,
#     que compara los textos por trozos de 3 letras y tolera errores de tipeo o tildes de menos.
#     Se usa como plan B, cuando lo anterior no encontró nada (lo decide la capa de aplicación):
#     si no, "Panadería Eta" trae también a "Panadería Beta", porque comparten casi todo el texto.
# No muestra las empresas que se unieron a otra por ser duplicadas (unida_a_id).
# Ordena primero las de nombre más parecido, y después por nombre.
# Todos los valores van como parámetros (%(nombre)s): nunca se arma el SQL con el texto escrito.
_CONSULTA_BUSCAR = """
    SELECT e.id,
           coalesce(e.nombre_comercial, e.razon_social) AS nombre,
           e.razon_social,
           e.avance,
           dg.nombre AS division,
           ap.nombre AS actividad
    FROM empresa e
    LEFT JOIN direccion d            ON d.empresa_id = e.id AND d.tipo = 'propia' AND d.activo
    LEFT JOIN division_geografica dg ON dg.id = d.division_id
    LEFT JOIN empresa_actividad ea   ON ea.empresa_id = e.id AND ea.principal AND ea.activo
    LEFT JOIN actividad_productiva ap ON ap.id = ea.actividad_id
    WHERE e.unida_a_id IS NULL
      AND (
            e.nombre_comercial ILIKE %(patron)s
         OR e.razon_social     ILIKE %(patron)s
         OR (%(con_parecidos)s AND (
                similarity(coalesce(e.nombre_comercial, ''), %(texto)s) >= %(umbral)s
             OR similarity(coalesce(e.razon_social, ''), %(texto)s)     >= %(umbral)s
            ))
         OR d.calle ILIKE %(patron)s
         OR (%(digitos)s::text IS NOT NULL AND e.cuit = %(digitos)s)
         OR (%(digitos)s::text IS NOT NULL AND EXISTS (
                SELECT 1
                FROM medio_contacto m
                WHERE m.empresa_id = e.id
                  AND m.activo
                  AND m.tipo IN ('telefono', 'whatsapp')
                  AND regexp_replace(m.valor, '[^0-9]', '', 'g') LIKE %(patron_digitos)s
            ))
      )
    ORDER BY greatest(similarity(coalesce(e.nombre_comercial, ''), %(texto)s),
                      similarity(coalesce(e.razon_social, ''), %(texto)s)) DESC,
             nombre
    LIMIT %(limite)s
"""

# Cuánto tiene que parecerse un nombre para aparecer como coincidencia aproximada (de 0 a 1).
# 0,3 es el valor por defecto de pg_trgm. Pendiente: ajustarlo probando (maestro, sección 11.1).
# Probado el 04/12: como única regla marcaba de más (ver con_parecidos); como plan B, alcanza.
UMBRAL_NOMBRE_PARECIDO = 0.3


def buscar(
    connection: psycopg.Connection,
    texto: str,
    digitos: str | None,
    limite: int,
    con_parecidos: bool = False,
) -> list[EmpresaEncontrada]:
    """Busca empresas por nombre, calle, CUIT o teléfono.

    Args:
        connection: Conexión abierta a la base.
        texto: Lo que escribió la persona, sin espacios de más.
        digitos: Los números del texto, si son al menos 6; si no, None (no busca por CUIT ni teléfono).
        limite: Cantidad máxima de resultados.
        con_parecidos: Si también trae las empresas de nombre parecido (ver UMBRAL_NOMBRE_PARECIDO).

    Returns:
        Las empresas encontradas, de la más parecida a la menos parecida.

    Raises:
        DatabaseQueryError: Si falla la consulta.
    """
    parametros = {
        "texto": texto,
        "patron": _patron_que_contiene(texto),
        "umbral": UMBRAL_NOMBRE_PARECIDO,
        "con_parecidos": con_parecidos,
        "digitos": digitos,
        "patron_digitos": _patron_que_contiene(digitos) if digitos else None,
        "limite": limite,
    }
    try:
        filas = connection.execute(_CONSULTA_BUSCAR, parametros).fetchall()
    except psycopg.Error as error:
        raise DatabaseQueryError("Falló la búsqueda de empresas.") from error
    return [EmpresaEncontrada(*fila) for fila in filas]


def _patron_que_contiene(texto: str) -> str:
    """Arma el patrón de ILIKE o LIKE para "contiene este texto".

    En esos patrones, % y _ son comodines. Si la persona escribe uno, se busca tal cual
    (por eso se les antepone \\, el carácter de escape por defecto de PostgreSQL).
    """
    escapado = texto.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escapado}%"

# ---------------------------------------------------------------------------------------------
# Alta manual (pantalla 1, parte 2): lecturas
# ---------------------------------------------------------------------------------------------

# Códigos de la auditoría del alta (decisión del 05/12: minúscula, sin tildes). Los usan tanto
# la consulta que lee la última fuente como los INSERT del alta: así no pueden quedar distintos.
_ACCION_ALTA = "alta"
_ENTIDAD_EMPRESA = "empresa"
_ENTIDAD_DATO_CONTROLADO = "dato_controlado"

# La versión más nueva del criterio de alta que ya rige hoy. "Hoy" en hora argentina: la base
# trabaja en UTC, y entre las 21 y las 24 de Buenos Aires en UTC ya es el día siguiente.
_CONSULTA_CRITERIO_VIGENTE = """
    SELECT id
    FROM criterio_alta
    WHERE vigente_desde <= (now() AT TIME ZONE 'America/Argentina/Buenos_Aires')::date
    ORDER BY vigente_desde DESC, version DESC
    LIMIT 1
"""

# La fuente de la última empresa que dio de alta este usuario. empresa no tiene "creada por":
# quién la dio de alta solo está en la auditoría. a.id crece con cada fila: el mayor es el último.
_CONSULTA_ULTIMA_FUENTE = """
    SELECT e.fuente_alta_id
    FROM auditoria a
    JOIN empresa e ON e.id = a.entidad_id
    WHERE a.usuario_id = %(usuario_id)s
      AND a.accion = %(accion)s
      AND a.entidad = %(entidad)s
    ORDER BY a.id DESC
    LIMIT 1
"""

# El nombre con el que se muestra una empresa: el comercial o, si no tiene, la razón social.
_CONSULTA_NOMBRE = """
    SELECT coalesce(nombre_comercial, razon_social)
    FROM empresa
    WHERE id = %(empresa_id)s
"""


def criterio_alta_vigente(connection: psycopg.Connection) -> int | None:
    """Devuelve el id del criterio de alta que rige hoy.

    Args:
        connection: Conexión abierta a la base.

    Returns:
        El id del criterio, o None si no hay ninguno vigente (falta en los datos iniciales).

    Raises:
        DatabaseQueryError: Si falla la consulta.
    """
    return _un_valor(connection, _CONSULTA_CRITERIO_VIGENTE, {}, "el criterio de alta vigente")


def ultima_fuente_del_usuario(connection: psycopg.Connection, usuario_id: int) -> int | None:
    """Devuelve la fuente de la última empresa que dio de alta un usuario.

    Se usa como valor por defecto en el formulario. Puede devolver una fuente que hoy ya no
    está aprobada: quien la usa tiene que comprobar que siga en la lista.

    Args:
        connection: Conexión abierta a la base.
        usuario_id: El usuario que está cargando.

    Returns:
        El id de la fuente, o None si el usuario todavía no dio de alta ninguna empresa.

    Raises:
        DatabaseQueryError: Si falla la consulta.
    """
    parametros = {
        "usuario_id": usuario_id,
        "accion": _ACCION_ALTA,
        "entidad": _ENTIDAD_EMPRESA,
    }
    return _un_valor(connection, _CONSULTA_ULTIMA_FUENTE, parametros, "la última fuente usada")


def nombre_de_empresa(connection: psycopg.Connection, empresa_id: int) -> str | None:
    """Devuelve el nombre con el que se muestra una empresa.

    Args:
        connection: Conexión abierta a la base.
        empresa_id: Identificador de la empresa.

    Returns:
        El nombre comercial o, si no tiene, la razón social; None si la empresa no existe.

    Raises:
        DatabaseQueryError: Si falla la consulta.
    """
    return _un_valor(connection, _CONSULTA_NOMBRE, {"empresa_id": empresa_id}, "el nombre de la empresa")


def _un_valor(connection: psycopg.Connection, consulta: str, parametros: dict, que: str):
    """Ejecuta una consulta que devuelve, como mucho, un valor, y lo devuelve (o None si no hay fila)."""
    try:
        fila = connection.execute(consulta, parametros).fetchone()
    except psycopg.Error as error:
        raise DatabaseQueryError(f"Falló la consulta de {que}.") from error
    return fila[0] if fila else None


# ---------------------------------------------------------------------------------------------
# Alta manual: comprobación de lo elegido
# ---------------------------------------------------------------------------------------------
# Cada consulta lleva FOR SHARE: las filas que devuelve quedan bloqueadas contra cambios
# (desactivar, desaprobar, borrar) hasta que termina la transacción del alta. Así, lo que se
# comprobó sigue siendo cierto cuando se escribe. Dos altas a la vez no se esperan entre sí:
# los bloqueos FOR SHARE son compatibles. Quien quiera modificar esas filas, sí espera.
# Funciona solo si se usan dentro de la misma conexión y transacción que las escrituras.

# La misma condición que la lista de fuentes (listas.py, _FUENTES): si cambia una, cambiar la otra.
_CONSULTA_FUENTE_VIGENTE = """
    SELECT id
    FROM fuente
    WHERE id = %(id)s AND activa AND aprobada_por IS NOT NULL
    FOR SHARE
"""

_CONSULTA_DIVISION_VIGENTE = """
    SELECT nombre
    FROM division_geografica
    WHERE id = %(id)s AND activo
    FOR SHARE
"""

# ::int[] le dice a PostgreSQL el tipo del arreglo. Sin eso, una lista vacía llega como un
# arreglo sin tipo y la comparación puede fallar.
_CONSULTA_ACTIVIDADES_VIGENTES = """
    SELECT id
    FROM actividad_productiva
    WHERE id = ANY(%(ids)s::int[]) AND activo
    FOR SHARE
"""


def fuente_vigente(connection: psycopg.Connection, fuente_id: int) -> bool:
    """Indica si una fuente se puede usar en un alta, y la bloquea contra cambios hasta el COMMIT.

    Args:
        connection: La conexión de la transacción del alta.
        fuente_id: La fuente elegida.

    Returns:
        True si la fuente existe, está activa y aprobada.

    Raises:
        DatabaseQueryError: Si falla la consulta.
    """
    return _un_valor(connection, _CONSULTA_FUENTE_VIGENTE, {"id": fuente_id}, "la fuente") is not None


def division_vigente(connection: psycopg.Connection, division_id: int) -> str | None:
    """Devuelve el nombre de una división si está activa, y la bloquea contra cambios hasta el COMMIT.

    El nombre se usa en el valor del dato controlado de la dirección propia.

    Args:
        connection: La conexión de la transacción del alta.
        division_id: La división elegida.

    Returns:
        El nombre de la división, o None si no existe o no está activa.

    Raises:
        DatabaseQueryError: Si falla la consulta.
    """
    return _un_valor(connection, _CONSULTA_DIVISION_VIGENTE, {"id": division_id}, "la división")


def actividades_vigentes(connection: psycopg.Connection, actividad_ids: list[int]) -> set[int]:
    """Devuelve cuáles de las actividades elegidas están activas, y las bloquea hasta el COMMIT.

    Args:
        connection: La conexión de la transacción del alta.
        actividad_ids: La principal y las adicionales elegidas.

    Returns:
        Los ids que existen y están activos. Si falta alguno de los pedidos, no se puede usar.

    Raises:
        DatabaseQueryError: Si falla la consulta.
    """
    try:
        filas = connection.execute(
            _CONSULTA_ACTIVIDADES_VIGENTES, {"ids": list(actividad_ids)}
        ).fetchall()
    except psycopg.Error as error:
        raise DatabaseQueryError("Falló la consulta de las actividades.") from error
    return {fila[0] for fila in filas}

# ---------------------------------------------------------------------------------------------
# Alta manual: escrituras
# ---------------------------------------------------------------------------------------------
# Cada función escribe una tabla y devuelve el id nuevo cuando quien la llama lo necesita.
# El orden de los pasos lo pone application/, todo dentro de la misma transacción.

# avance no se escribe: la base pone 'identificado' por defecto.
# origen_alta va fijo: esta función es solo para el alta manual.
_INSERTAR_EMPRESA = """
    INSERT INTO empresa (
        nombre_comercial, razon_social, cuit, origen_alta,
        fuente_alta_id, criterio_alta_id, cantidad_locales
    )
    VALUES (
        %(nombre_comercial)s, %(razon_social)s, %(cuit)s, 'manual',
        %(fuente_id)s, %(criterio_id)s, %(cantidad_locales)s
    )
    RETURNING id
"""

# Nombre que PostgreSQL le pone por defecto al UNIQUE de la columna cuit (001_crear_tablas.sql).
_RESTRICCION_CUIT = "empresa_cuit_key"


def insertar_empresa(connection: psycopg.Connection, datos: DatosAlta, criterio_id: int) -> int:
    """Da de alta la empresa, en estado Identificado y con alta manual.

    Args:
        connection: La conexión de la transacción del alta.
        datos: Lo cargado en el formulario, ya validado.
        criterio_id: El criterio de alta vigente.

    Returns:
        El id de la empresa nueva.

    Raises:
        CuitRepetidoError: Si ya existe una empresa con ese CUIT.
        DatabaseQueryError: Si falla el INSERT por otro motivo.
    """
    parametros = {
        "nombre_comercial": datos.nombre_comercial,
        "razon_social": datos.razon_social,
        "cuit": datos.cuit,
        "fuente_id": datos.fuente_id,
        "criterio_id": criterio_id,
        "cantidad_locales": datos.cantidad_locales,
    }
    try:
        return connection.execute(_INSERTAR_EMPRESA, parametros).fetchone()[0]
    # El caso particular va primero: UniqueViolation también es un psycopg.Error, y si el
    # except general estuviera arriba, lo atraparía antes.
    except psycopg.errors.UniqueViolation as error:
        if error.diag.constraint_name == _RESTRICCION_CUIT:
            raise CuitRepetidoError("Ya existe una empresa con ese CUIT.") from error
        raise DatabaseQueryError("Falló el alta de la empresa.") from error
    except psycopg.Error as error:
        raise DatabaseQueryError("Falló el alta de la empresa.") from error


_INSERTAR_DIRECCION_PROPIA = """
    INSERT INTO direccion (empresa_id, tipo, calle, numero, division_id)
    VALUES (%(empresa_id)s, 'propia', %(calle)s, %(numero)s, %(division_id)s)
    RETURNING id
"""

# fuente_id: solo en las adicionales. La principal registra su procedencia en dato_controlado
# (decisión del 05/12, script 006). La base exige que toda adicional tenga fuente.
_INSERTAR_ACTIVIDAD = """
    INSERT INTO empresa_actividad (empresa_id, actividad_id, principal, fuente_id)
    VALUES (%(empresa_id)s, %(actividad_id)s, %(principal)s, %(fuente_id)s)
"""

# Medio general de la empresa (persona_id vacío). valido queda en false: nadie lo comprobó todavía.
_INSERTAR_MEDIO = """
    INSERT INTO medio_contacto (empresa_id, tipo, valor)
    VALUES (%(empresa_id)s, %(tipo)s, %(valor)s)
    RETURNING id
"""

# Origen fuente, con su fuente. estado queda en 'pendiente' y vigente en true (los valores por
# defecto): en el alta no se confirma nada (decisión del 05/12).
_INSERTAR_DATO_CONTROLADO = """
    INSERT INTO dato_controlado (entidad, entidad_id, campo, valor, origen, fuente_id, registrado_por)
    VALUES (%(entidad)s, %(entidad_id)s, %(campo)s, %(valor)s, 'fuente', %(fuente_id)s, %(usuario_id)s)
    RETURNING id
"""

# Solo ids: la auditoría nunca guarda datos personales. motivo queda vacío: el alta no lo pide.
_INSERTAR_AUDITORIA = """
    INSERT INTO auditoria (usuario_id, accion, entidad, entidad_id)
    VALUES (%(usuario_id)s, %(accion)s, %(entidad)s, %(entidad_id)s)
"""


def insertar_direccion_propia(
    connection: psycopg.Connection, empresa_id: int, datos: DatosAlta
) -> int:
    """Da de alta la dirección propia de la empresa.

    Args:
        connection: La conexión de la transacción del alta.
        empresa_id: La empresa recién creada.
        datos: Lo cargado en el formulario, ya validado (calle, número y división).

    Returns:
        El id de la dirección nueva.

    Raises:
        DatabaseQueryError: Si falla el INSERT.
    """
    parametros = {
        "empresa_id": empresa_id,
        "calle": datos.calle,
        "numero": datos.numero,
        "division_id": datos.division_id,
    }
    return _escribir(connection, _INSERTAR_DIRECCION_PROPIA, parametros, "la dirección")


def insertar_actividad(
    connection: psycopg.Connection,
    empresa_id: int,
    actividad_id: int,
    principal: bool,
    fuente_id: int | None,
) -> None:
    """Registra una actividad de la empresa: la principal o una adicional.

    Args:
        connection: La conexión de la transacción del alta.
        empresa_id: La empresa recién creada.
        actividad_id: La actividad.
        principal: True para la principal, False para una adicional.
        fuente_id: La fuente de una adicional. None para la principal.

    Raises:
        DatabaseQueryError: Si falla el INSERT (por ejemplo, una adicional sin fuente).
    """
    parametros = {
        "empresa_id": empresa_id,
        "actividad_id": actividad_id,
        "principal": principal,
        "fuente_id": fuente_id,
    }
    _escribir(connection, _INSERTAR_ACTIVIDAD, parametros, "la actividad")


def insertar_medio(connection: psycopg.Connection, empresa_id: int, tipo: str, valor: str) -> int:
    """Registra un medio general de contacto de la empresa, todavía sin comprobar.

    Args:
        connection: La conexión de la transacción del alta.
        empresa_id: La empresa recién creada.
        tipo: El código del tipo de medio ('telefono' o 'web' en el alta).
        valor: El número o la dirección web, tal como se escribió.

    Returns:
        El id del medio nuevo.

    Raises:
        DatabaseQueryError: Si falla el INSERT.
    """
    parametros = {"empresa_id": empresa_id, "tipo": tipo, "valor": valor}
    return _escribir(connection, _INSERTAR_MEDIO, parametros, "el medio de contacto")


def insertar_dato_controlado_de_alta(
    connection: psycopg.Connection,
    entidad: str,
    entidad_id: int,
    campo: str,
    valor: str,
    fuente_id: int,
    usuario_id: int,
) -> int:
    """Registra un dato controlado del alta y su auditoría, siempre juntos.

    La regla del maestro (01/12) dice que toda operación sobre un dato controlado escribe en
    dato_controlado y en auditoria en la misma transacción. Hacerlo en una sola función impide
    escribir uno sin el otro.

    Args:
        connection: La conexión de la transacción del alta.
        entidad: A qué tipo de registro pertenece el dato ('empresa', 'direccion' o 'medio').
        entidad_id: A qué registro.
        campo: Qué dato (por ejemplo, 'existencia').
        valor: El valor afirmado, como texto.
        fuente_id: De qué fuente vino.
        usuario_id: Quién lo cargó.

    Returns:
        El id del dato controlado nuevo.

    Raises:
        DatabaseQueryError: Si falla alguno de los dos INSERT.
    """
    parametros = {
        "entidad": entidad,
        "entidad_id": entidad_id,
        "campo": campo,
        "valor": valor,
        "fuente_id": fuente_id,
        "usuario_id": usuario_id,
    }
    dato_id = _escribir(connection, _INSERTAR_DATO_CONTROLADO, parametros, "el dato controlado")
    _auditar(connection, usuario_id, _ENTIDAD_DATO_CONTROLADO, dato_id)
    return dato_id


def auditar_alta_empresa(connection: psycopg.Connection, usuario_id: int, empresa_id: int) -> None:
    """Registra en la auditoría que un usuario dio de alta una empresa.

    Es la fila que después lee ultima_fuente_del_usuario().

    Args:
        connection: La conexión de la transacción del alta.
        usuario_id: Quién la dio de alta.
        empresa_id: La empresa nueva.

    Raises:
        DatabaseQueryError: Si falla el INSERT.
    """
    _auditar(connection, usuario_id, _ENTIDAD_EMPRESA, empresa_id)


def _auditar(connection: psycopg.Connection, usuario_id: int, entidad: str, entidad_id: int) -> None:
    """Escribe una fila de auditoría con la acción de alta."""
    parametros = {
        "usuario_id": usuario_id,
        "accion": _ACCION_ALTA,
        "entidad": entidad,
        "entidad_id": entidad_id,
    }
    _escribir(connection, _INSERTAR_AUDITORIA, parametros, "la auditoría")


def _escribir(connection: psycopg.Connection, consulta: str, parametros: dict, que: str) -> int | None:
    """Ejecuta un INSERT y devuelve el id que trae su RETURNING, o None si no tiene RETURNING.

    cursor.description describe las columnas que devuelve la instrucción: un INSERT sin
    RETURNING no devuelve ninguna, y description queda en None.
    """
    try:
        cursor = connection.execute(consulta, parametros)
    except psycopg.Error as error:
        raise DatabaseQueryError(f"Falló el alta de {que}.") from error
    if cursor.description is None:
        return None
    return cursor.fetchone()[0]    
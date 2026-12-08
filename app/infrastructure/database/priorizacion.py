"""Consultas de la lista priorizada (pantalla 3): los hechos por empresa y los cortes.

Solo lee. Las reglas (franja, motivo y orden) están en app/domain/priorizacion.py:
esta capa trae los datos y los entrega como objetos del dominio.
Decisiones: maestro, sección 11.1, "Pantalla 3, v1".
"""

import json
from decimal import Decimal

import psycopg

from app.domain.errors import ConfigurationError, DatabaseQueryError
from app.domain.priorizacion import CLAVE_CORTES, Cortes, EmpresaPriorizable

# Una fila por empresa que entra a la lista, con los hechos para priorizarla.
# Las columnas del SELECT final van en el mismo orden que los campos de
# EmpresaPriorizable: se arma con EmpresaPriorizable(*fila).
# Sin ORDER BY: el orden lo decide domain/.
_HECHOS = """
    WITH
    hoy AS (
        -- Fecha argentina: la base corre en UTC y a la noche cambiaría el conteo de días
        SELECT (now() AT TIME ZONE 'America/Argentina/Buenos_Aires')::date AS fecha
    ),
    empresas_base AS (
        -- Quién entra: Verificadas, ni excluidas ni No contactables
        SELECT e.id AS empresa_id,
               COALESCE(e.nombre_comercial, e.razon_social) AS nombre,
               e.fecha_alta
        FROM empresa e
        WHERE e.avance = 'verificado'
          AND NOT e.excluida
          AND NOT e.no_contactable
    ),
    direccion_zona AS (
        -- Una dirección por empresa: la de entrega principal y, si no hay, la propia.
        -- La unicidad la garantizan uq_direccion_entrega_principal y uq_direccion_propia.
        -- El polo solo cuenta si es de la de entrega
        SELECT DISTINCT ON (d.empresa_id)
               d.empresa_id,
               dg.zona_id,
               CASE WHEN d.tipo = 'entrega' THEN NULLIF(trim(d.polo_industrial), '') END
                   AS polo_industrial
        FROM direccion d
        JOIN division_geografica dg ON dg.id = d.division_id
        WHERE d.activo
          AND ((d.tipo = 'entrega' AND d.principal) OR d.tipo = 'propia')
        ORDER BY d.empresa_id, (d.tipo = 'entrega') DESC
    ),
    ultima_consulta AS (
        -- La última consulta al Registro No Llame de cada medio
        SELECT DISTINCT ON (c.medio_id) c.medio_id, c.fecha, c.inscripto
        FROM consulta_no_llame c
        ORDER BY c.medio_id, c.fecha DESC, c.id DESC
    ),
    con_medio_permitido AS (
        -- Medio permitido: teléfono, WhatsApp o mail, activo y válido, de la empresa o de una
        -- persona activa y no excluida. Teléfono y WhatsApp, con una consulta al Registro de
        -- 30 días o menos que dio no inscripto (CA-17)
        SELECT DISTINCT m.empresa_id
        FROM medio_contacto m
        LEFT JOIN persona_contacto p ON p.id = m.persona_id
        LEFT JOIN ultima_consulta uc ON uc.medio_id = m.id
        CROSS JOIN hoy
        WHERE m.activo
          AND m.valido
          AND m.tipo IN ('telefono', 'whatsapp', 'mail')
          AND (m.persona_id IS NULL OR (p.activo AND NOT p.excluida))
          AND (m.tipo = 'mail'
               OR (uc.inscripto = false AND hoy.fecha - uc.fecha <= 30))
    ),
    consumo_usado AS (
        -- Un valor por empresa y producto: el declarado si tiene valor (Informado o No
        -- consume), si no el estimado. No informa y No se pudo obtener no participan.
        -- Un rango se toma por su punto medio. Unicidad: uq_consumo_producto_vigente
        SELECT DISTINCT ON (c.empresa_id, c.producto_id)
               c.empresa_id,
               c.producto_id,
               CASE WHEN c.tipo = 'declarado' AND c.situacion = 'no_consume' THEN 0
                    ELSE (c.consumo_min + c.consumo_max) / 2
               END AS consumo_t_mes
        FROM consumo_producto c
        WHERE c.vigente
          AND (c.tipo = 'estimado' OR c.situacion IN ('informado', 'no_consume'))
        ORDER BY c.empresa_id, c.producto_id, (c.tipo = 'declarado') DESC
    ),
    volumen AS (
        -- Agregación condicional por modalidad. Sin fila en info_producto: sin determinar.
        -- Lo que se compra directo no suma, pero cuenta como dato conocido
        SELECT cu.empresa_id,
               SUM(cu.consumo_t_mes) FILTER (WHERE ip.modalidad = 'distribuidor') AS abastecible,
               SUM(cu.consumo_t_mes) FILTER (
                   WHERE ip.modalidad IS NULL OR ip.modalidad = 'sin_determinar'
               ) AS sin_determinar,
               COUNT(*) FILTER (WHERE ip.modalidad IN ('distribuidor', 'directo'))
                   AS productos_con_datos
        FROM consumo_usado cu
        LEFT JOIN info_producto ip
               ON ip.empresa_id = cu.empresa_id AND ip.producto_id = cu.producto_id
        GROUP BY cu.empresa_id
    )
    SELECT eb.empresa_id,
           eb.nombre,
           es.id AS estrato_id,
           ap.nombre AS actividad,
           z.nombre AS zona,
           dz.polo_industrial IS NOT NULL AS en_polo,
           -- NULL: sin determinar. 0: cero conocido
           CASE WHEN COALESCE(v.productos_con_datos, 0) > 0
                THEN COALESCE(v.abastecible, 0)
           END AS volumen_abastecible,
           COALESCE(v.sin_determinar, 0) AS volumen_sin_determinar,
           eb.fecha_alta
    FROM empresas_base eb
    JOIN empresa_actividad ea
         ON ea.empresa_id = eb.empresa_id AND ea.principal AND ea.activo
    JOIN actividad_productiva ap ON ap.id = ea.actividad_id
    JOIN direccion_zona dz ON dz.empresa_id = eb.empresa_id
    JOIN zona_comercial z ON z.id = dz.zona_id
    JOIN estrato es
         ON es.actividad_id = ea.actividad_id AND es.zona_id = dz.zona_id AND es.activo
    JOIN con_medio_permitido cmp ON cmp.empresa_id = eb.empresa_id
    LEFT JOIN volumen v ON v.empresa_id = eb.empresa_id
"""

# Los cortes de las franjas: un JSON en la tabla configuracion.
_CORTES = """
    SELECT valor
    FROM configuracion
    WHERE clave = %s
"""



def hechos_por_empresa(connection: psycopg.Connection) -> list[EmpresaPriorizable]:
    """Devuelve los hechos de las empresas que entran a la lista priorizada.

    Args:
        connection: Conexión abierta a la base.

    Returns:
        Una fila por empresa, sin orden: el orden lo decide domain/.

    Raises:
        DatabaseQueryError: Si falla la consulta.
    """
    try:
        filas = connection.execute(_HECHOS).fetchall()
    except psycopg.Error as error:
        raise DatabaseQueryError("Falló la consulta de la lista priorizada.") from error
    # Las columnas vienen en el orden de los campos de EmpresaPriorizable.
    return [EmpresaPriorizable(*fila) for fila in filas]


def cortes(connection: psycopg.Connection) -> Cortes:
    """Lee y valida los cortes de las franjas de la configuración.

    Args:
        connection: Conexión abierta a la base.

    Returns:
        Los cortes validados.

    Raises:
        DatabaseQueryError: Si falla la consulta.
        ConfigurationError: Si la clave no está, el JSON está roto o los valores
            no son válidos (sin cortes válidos no hay lista: decisión del 08/12).
    """
    try:
        fila = connection.execute(_CORTES, (CLAVE_CORTES,)).fetchone()
    except psycopg.Error as error:
        raise DatabaseQueryError("Falló la consulta de los cortes de las franjas.") from error
    if fila is None:
        raise ConfigurationError(f"{CLAVE_CORTES}: falta en la tabla configuracion")
    try:
        # parse_float=Decimal: un 10.5 llega como Decimal, nunca como float.
        valor = json.loads(fila[0], parse_float=Decimal)
    except json.JSONDecodeError as error:
        raise ConfigurationError(f"{CLAVE_CORTES}: el JSON no es válido") from error
    return Cortes.desde_configuracion(valor)
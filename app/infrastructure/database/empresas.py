"""Consultas a la base sobre las empresas (pantalla 1: buscar o agregar)."""

import psycopg

from app.domain.empresa import EmpresaEncontrada
from app.domain.errors import DatabaseQueryError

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

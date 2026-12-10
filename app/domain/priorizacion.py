"""Reglas de la lista priorizada (pantalla 3).

Recibe los hechos por empresa que trae la consulta (EmpresaPriorizable) y
calcula la franja, el motivo y el orden dentro de cada estrato. Es puro: no
importa nada de otras capas ni toca la base, así el orden se prueba sin red.
Decisiones: maestro, sección 11.1, "Pantalla 3, v1".
"""
import unicodedata
from dataclasses import dataclass
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

from app.domain.errors import ConfigurationError

# Códigos de las franjas. Son únicos y compartidos: los usan el orden,
# el motivo y el filtro de la pantalla.
FRANJA_ALTA = "alta"
FRANJA_MEDIA = "media"
FRANJA_BAJA = "baja"
FRANJA_SIN_DETERMINAR = "sin_determinar"

# Posición de cada franja dentro del estrato: sin determinar va al final
# (pasos 1 y 2 de la regla de priorización).
ORDEN_DE_FRANJAS = {
    FRANJA_ALTA: 0,
    FRANJA_MEDIA: 1,
    FRANJA_BAJA: 2,
    FRANJA_SIN_DETERMINAR: 3,
}

# Clave de la tabla configuracion donde están los cortes.
CLAVE_CORTES = "priorizacion_franjas"


@dataclass(frozen=True)
class Cortes:
    """Cortes de las franjas de volumen abastecible, en t/mes.

    Se validan al crearse: si están mal, no hay lista (decisión del 08/12:
    una lista ordenada con cortes equivocados es peor que ninguna).
    """

    alta_desde: Decimal
    media_desde: Decimal

    def __post_init__(self) -> None:
        if not (Decimal(0) < self.media_desde < self.alta_desde):
            raise ConfigurationError(
                f"{CLAVE_CORTES}: tiene que cumplirse 0 < franja_media_desde "
                f"({self.media_desde}) < franja_alta_desde ({self.alta_desde})"
            )

    @classmethod
    def desde_configuracion(cls, valor: object) -> "Cortes":
        """Crea los cortes a partir del JSON ya leído de la configuración.

        Args:
            valor: El resultado de json.loads(..., parse_float=Decimal).

        Returns:
            Los cortes validados.

        Raises:
            ConfigurationError: Si no es un objeto, falta un campo, un valor
                no es un número o no se cumple 0 < media < alta.
        """
        if not isinstance(valor, dict):
            raise ConfigurationError(f"{CLAVE_CORTES}: se esperaba un objeto JSON")
        return cls(
            alta_desde=_numero(valor, "franja_alta_desde"),
            media_desde=_numero(valor, "franja_media_desde"),
        )


def _numero(valor: dict, campo: str) -> Decimal:
    """Lee un campo numérico de los cortes y lo devuelve como Decimal."""
    if campo not in valor:
        raise ConfigurationError(f"{CLAVE_CORTES}: falta {campo}")
    numero = valor[campo]
    # bool va primero: en Python, True es un int y pasaría como 1.
    if isinstance(numero, bool) or not isinstance(numero, (int, Decimal)):
        raise ConfigurationError(f"{CLAVE_CORTES}: {campo} no es un número")
    return Decimal(numero)




@dataclass(frozen=True)
class EmpresaPriorizable:
    """Los hechos de una empresa, tal como los trae la consulta, sin cálculos."""

    empresa_id: int
    nombre: str
    estrato_id: int
    actividad: str
    zona: str
    en_polo: bool
    # None: sin determinar (ningún producto con consumo y modalidad conocida).
    # 0: cero conocido (compra todo directo o no consume).
    volumen_abastecible: Decimal | None
    volumen_sin_determinar: Decimal
    fecha_alta: datetime


@dataclass(frozen=True)
class EmpresaPriorizada:
    """Una empresa con lo que calcula la regla.

    Contiene los hechos sin copiarlos, para que se distinga lo que vino de la
    base de lo que se calculó.
    """

    empresa: EmpresaPriorizable
    franja: str
    motivo: str
    posicion: int  # 1 es la primera de su estrato; el filtro no la cambia


def franja(volumen: Decimal | None, cortes: Cortes) -> str:
    """Clasifica un volumen abastecible en su franja.

    Args:
        volumen: t/mes; None si es sin determinar.
        cortes: Los cortes validados.

    Returns:
        El código de la franja. Los cortes son "desde": el valor del corte
        pertenece a la franja de arriba.
    """
    if volumen is None:
        return FRANJA_SIN_DETERMINAR
    if volumen >= cortes.alta_desde:
        return FRANJA_ALTA
    if volumen >= cortes.media_desde:
        return FRANJA_MEDIA
    return FRANJA_BAJA




# Texto de cada franja en el motivo. Sin determinar no tiene franja:
# su motivo empieza con "Volumen sin determinar".
_ETIQUETA_DE_FRANJA = {
    FRANJA_ALTA: "Prioridad alta",
    FRANJA_MEDIA: "Prioridad media",
    FRANJA_BAJA: "Prioridad baja",
}

_UN_DECIMAL = Decimal("0.1")


def formato_toneladas(valor: Decimal) -> str:
    """Muestra un volumen en t/mes, como se lee en Argentina.

    Coma decimal, hasta 1 decimal, sin ceros de más, redondeo medio para
    arriba. Un positivo menor que 0,1 se muestra como "<0,1 t/mes" para no
    confundirlo con el cero conocido. Es solo para mostrar: el orden usa
    el valor completo.

    Args:
        valor: t/mes, mayor o igual que 0.

    Returns:
        El texto, por ejemplo "12 t/mes", "1,5 t/mes" o "<0,1 t/mes".
    """
    if Decimal(0) < valor < _UN_DECIMAL:
        return "<0,1 t/mes"
    # ROUND_HALF_UP: 0,15 da 0,2. El redondeo por defecto (al par) daría
    # 0,2 para 0,25, y en pantalla parecería un error.
    texto = f"{valor.quantize(_UN_DECIMAL, rounding=ROUND_HALF_UP):f}"
    if texto.endswith(".0"):
        texto = texto[:-2]
    return f"{texto.replace('.', ',')} t/mes"


def motivo(empresa: EmpresaPriorizable, franja_empresa: str) -> str:
    """Arma el motivo visible de la prioridad (CA-56).

    Args:
        empresa: Los hechos de la empresa.
        franja_empresa: Su franja, calculada con franja().

    Returns:
        Por ejemplo "Prioridad media · En polo industrial · Volumen abastecible:
        5 t/mes · Otros 2 t/mes: no se sabe a quién compra". La pantalla muestra cada
        criterio en su propia línea.
    """
    if franja_empresa == FRANJA_SIN_DETERMINAR:
        partes = ["Prioridad sin determinar", "Sin datos para calcular el volumen"]
    else:
        partes = [_ETIQUETA_DE_FRANJA[franja_empresa]]
        if empresa.en_polo:
            partes.append("En polo industrial")
        partes.append(f"Volumen abastecible: {formato_toneladas(empresa.volumen_abastecible)}")
    # La parte con modalidad sin determinar se muestra aparte y no anula el resto.
    if empresa.volumen_sin_determinar > 0:
        partes.append(f"Otros {formato_toneladas(empresa.volumen_sin_determinar)}: no se sabe a quién compra")
    return " · ".join(partes)



def clave_alfabetica(texto: str) -> str:
    """Texto para comparar: sin tildes y en minúsculas ("Épsilon" va con la E)."""
    descompuesto = unicodedata.normalize("NFD", texto)
    return "".join(c for c in descompuesto if not unicodedata.combining(c)).casefold()


def _clave_en_estrato(empresa: EmpresaPriorizable, franja_empresa: str) -> tuple:
    """Clave de orden dentro del estrato. Equivale a un ORDER BY de varias columnas:
    franja ASC, en_polo DESC, volumen DESC, fecha_alta DESC, empresa_id DESC.
    """
    return (
        ORDEN_DE_FRANJAS[franja_empresa],
        not empresa.en_polo,
        -(empresa.volumen_abastecible or Decimal(0)),
        -empresa.fecha_alta.timestamp(),
        -empresa.empresa_id,
    )


def priorizar(empresas: list[EmpresaPriorizable], cortes: Cortes) -> list[EmpresaPriorizada]:
    """Ordena las empresas dentro de cada estrato, con su franja, motivo y posición.

    Args:
        empresas: Los hechos de la consulta, en cualquier orden.
        cortes: Los cortes validados.

    Returns:
        Las empresas por estrato (zona y actividad, alfabético sin tildes) y,
        dentro de cada estrato, en el orden de la regla, con la posición desde 1.
    """
    por_estrato: dict[int, list[EmpresaPriorizable]] = {}
    for empresa in empresas:
        por_estrato.setdefault(empresa.estrato_id, []).append(empresa)

    def clave_del_estrato(grupo: list[EmpresaPriorizable]) -> tuple:
        # Todas las empresas del grupo comparten zona y actividad.
        primera = grupo[0]
        return (clave_alfabetica(primera.zona), clave_alfabetica(primera.actividad), primera.estrato_id)

    resultado: list[EmpresaPriorizada] = []
    for grupo in sorted(por_estrato.values(), key=clave_del_estrato):
        con_franja = [(e, franja(e.volumen_abastecible, cortes)) for e in grupo]
        con_franja.sort(key=lambda par: _clave_en_estrato(*par))
        for posicion, (empresa, franja_empresa) in enumerate(con_franja, start=1):
            resultado.append(
                EmpresaPriorizada(
                    empresa=empresa,
                    franja=franja_empresa,
                    motivo=motivo(empresa, franja_empresa),
                    posicion=posicion,
                )
            )
    return resultado


def filtrar(
    lista: list[EmpresaPriorizada],
    actividad: str | None = None,
    zona: str | None = None,
    franja_elegida: str | None = None,
) -> list[EmpresaPriorizada]:
    """Achica la lista ya priorizada. No reordena ni cambia la posición.

    Args:
        lista: El resultado de priorizar().
        actividad: Nombre de la actividad, o None para no filtrar.
        zona: Nombre de la zona, o None para no filtrar.
        franja_elegida: Código de la franja, o None para no filtrar.

    Returns:
        Las filas que cumplen todos los filtros indicados, en el mismo orden.
    """
    return [
        fila
        for fila in lista
        if (actividad is None or fila.empresa.actividad == actividad)
        and (zona is None or fila.empresa.zona == zona)
        and (franja_elegida is None or fila.franja == franja_elegida)
    ]
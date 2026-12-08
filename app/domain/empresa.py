"""Reglas de una empresa que no dependen de la base ni de la pantalla.

Por ahora, las de la pantalla 1: el CUIT y los nombres del alta manual, y cómo se ve una empresa
en la lista del buscador. Son reglas puras: reciben datos y responden, sin consultar nada.
Por eso se prueban sin base de datos.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

# Pesos del dígito verificador del CUIT, uno por cada uno de los 10 primeros dígitos.
# Es el algoritmo público de ARCA (ex AFIP), llamado "módulo 11".
_PESOS_CUIT = (5, 4, 3, 2, 7, 6, 5, 4, 3, 2)

MENSAJE_CUIT_INVALIDO = "El CUIT no es válido: revisá los 11 números."
MENSAJE_CUIT_REPETIDO = "Ya existe una empresa con ese CUIT."
MENSAJE_SIN_NOMBRE = "Completá el nombre comercial o la razón social."
MENSAJE_SIN_ACTIVIDAD = "Elegí la actividad principal."
MENSAJE_SIN_CALLE = "Completá la calle de la dirección."
MENSAJE_SIN_NUMERO = "Completá el número de la dirección (si no tiene, escribí s/n)."
MENSAJE_SIN_DIVISION = "Elegí la división de la dirección."
MENSAJE_SIN_FUENTE = "Elegí la fuente de los datos."
MENSAJE_ADICIONAL_ES_LA_PRINCIPAL = (
    "La actividad principal no puede estar marcada también en otras actividades."
)
MENSAJE_LOCALES_INVALIDO = "La cantidad de locales tiene que ser un número entero mayor que cero."
# Para un id que no es un número o que no está en la lista vigente. Con el formulario usado
# normalmente no aparece: solo si alguien cambió un valor a mano (herramientas del navegador).
MENSAJE_OPCION_INVALIDA = "Elegí una opción de la lista."

# Mínimo de números de un teléfono. Es el mismo mínimo con el que el buscador busca por
# teléfono: un teléfono más corto se guardaría, pero después no se lo podría encontrar.
MINIMO_DIGITOS_TELEFONO = 6
MENSAJE_TELEFONO_CORTO = f"El teléfono tiene que tener al menos {MINIMO_DIGITOS_TELEFONO} números."


@dataclass(frozen=True)
class DatosAlta:
    """Lo que se cargó en el formulario de alta manual, ya limpio y convertido.

    Representa lo que la persona escribió, aunque esté incompleto: por eso los campos
    obligatorios admiten None. Que falte algo lo dice errores_del_alta(), no este objeto.
    frozen=True: una vez armado no se modifica, igual que una fila leída de la base.

    Attributes:
        nombre_comercial: Nombre con el que opera, o None.
        razon_social: Nombre legal, o None.
        cuit: Solo los números, o None si no se informó (es opcional).
        actividad_id: Id de la actividad principal, o None si no se eligió.
        adicionales_ids: Ids de las otras actividades marcadas (puede estar vacío).
        calle: Calle o ruta de la dirección propia, o None.
        numero: Altura, o None. Es texto: admite "s/n" o "km 12".
        division_id: Id de la división geográfica, o None si no se eligió.
        fuente_id: Id de la fuente de los datos, o None si no se eligió.
        telefono: Tal como se escribió, sin espacios en los extremos, o None.
        web: Tal como se escribió, sin espacios en los extremos, o None.
        cantidad_locales: Cantidad aproximada de locales, o None si no se informó.
    """

    nombre_comercial: str | None
    razon_social: str | None
    cuit: str | None
    actividad_id: int | None
    # tuple y no list: una lista se podría modificar aunque el objeto sea frozen.
    adicionales_ids: tuple[int, ...]
    calle: str | None
    numero: str | None
    division_id: int | None
    fuente_id: int | None
    telefono: str | None
    web: str | None
    cantidad_locales: int | None

def normalizar_cuit(texto: str | None) -> str | None:
    """Deja el CUIT como se guarda en la base: solo los números, sin guiones ni espacios.

    El CUIT es opcional en el alta manual: si viene vacío, devuelve None (sin CUIT).
    No valida: solo limpia. Por ejemplo, "30-00000000-7" pasa a "30000000007".

    Args:
        texto: Lo que escribió la persona, tal cual.

    Returns:
        El CUIT sin separadores, o None si no se informó.
    """
    if texto is None:
        return None
    limpio = texto.replace("-", "").replace(" ", "").replace(".", "")
    return limpio or None


def cuit_es_valido(cuit: str) -> bool:
    """Indica si un CUIT ya normalizado tiene 11 números y el dígito verificador correcto.

    La base también exige los 11 números (un CHECK en la tabla empresa), pero no el dígito
    verificador. Las dos validaciones cumplen funciones distintas: esta da un mensaje que la
    persona entiende antes de guardar; la de la base protege los datos si algo se escapara.

    Pendiente (maestro, sección 11.1): validar también el prefijo (20, 23, 27, 30, 33...).

    Args:
        cuit: El CUIT sin separadores (ver normalizar_cuit).

    Returns:
        True si el formato y el dígito verificador son correctos.
    """
    if len(cuit) != 11 or not cuit.isdigit():
        return False
    suma = sum(int(digito) * peso for digito, peso in zip(cuit[:10], _PESOS_CUIT))
    verificador = 11 - suma % 11
    if verificador == 11:
        verificador = 0
    # Con resultado 10 no hay un dígito posible: ARCA no asigna esos números.
    if verificador == 10:
        return False
    return verificador == int(cuit[10])


def _texto(valor: str | None) -> str | None:
    """Saca los espacios de los extremos. Vacío o solo espacios cuenta como no informado (None)."""
    if valor is None:
        return None
    return valor.strip() or None


def _entero(valor: str | None) -> tuple[int | None, bool]:
    """Convierte un texto del formulario en un número entero.

    Returns:
        El número (o None si no se informó) y si el texto era válido. Vacío es válido:
        significa "no se eligió" o "no se informó", y eso lo controla errores_del_alta().
        "abc" o "1.5" no son válidos.
    """
    texto = _texto(valor)
    if texto is None:
        return None, True
    try:
        return int(texto), True
    except ValueError:
        return None, False


def datos_del_formulario(
    campos: Mapping[str, str], adicionales: Sequence[str]
) -> tuple[DatosAlta, list[str]]:
    """Convierte lo que mandó el formulario de alta en DatosAlta, limpio y con los números convertidos.

    No aplica las reglas del alta (qué es obligatorio, etc.): eso lo hace errores_del_alta().
    Solo informa lo que no se pudo convertir, para que la pantalla no termine en un error técnico.

    Args:
        campos: Cada campo del formulario, por el nombre del atributo de DatosAlta
            (por ejemplo, "actividad_id": "1"). Un campo que falta cuenta como vacío.
        adicionales: Los valores de las casillas marcadas de otras actividades.

    Returns:
        Los datos del formulario y los mensajes de error de conversión (vacío si no hubo).
    """
    errores = []

    def entero(nombre: str, mensaje: str) -> int | None:
        # Función auxiliar dentro de la función: así cada conversión anota su error en la
        # misma lista "errores", sin repetir el try en cada campo.
        numero, valido = _entero(campos.get(nombre))
        if not valido and mensaje not in errores:
            errores.append(mensaje)
        return numero

    # Las casillas vacías no cuentas. Las repetidas se conservan: las detecta errores_del_alta().
    adicionales_ids = []
    for valor in adicionales:
        numero, valido = _entero(valor)
        if not valido:
            if MENSAJE_OPCION_INVALIDA not in errores:
                errores.append(MENSAJE_OPCION_INVALIDA)
        elif numero is not None:
            adicionales_ids.append(numero)

    datos = DatosAlta(
        nombre_comercial=_texto(campos.get("nombre_comercial")),
        razon_social=_texto(campos.get("razon_social")),
        cuit=normalizar_cuit(_texto(campos.get("cuit"))),
        actividad_id=entero("actividad_id", MENSAJE_OPCION_INVALIDA),
        adicionales_ids=tuple(adicionales_ids),
        calle=_texto(campos.get("calle")),
        numero=_texto(campos.get("numero")),
        division_id=entero("division_id", MENSAJE_OPCION_INVALIDA),
        fuente_id=entero("fuente_id", MENSAJE_OPCION_INVALIDA),
        telefono=_texto(campos.get("telefono")),
        web=_texto(campos.get("web")),
        cantidad_locales=entero("cantidad_locales", MENSAJE_LOCALES_INVALIDO),
    )
    return datos, errores

def errores_del_alta(datos: DatosAlta) -> list[str]:
    """Revisa las reglas del alta manual que no necesitan consultar la base.

    Las que sí la necesitan las controla la capa de aplicación: que las opciones elegidas
    sigan vigentes y que el CUIT no esté repetido. Devuelve todos los errores juntos, en el
    orden de los campos del formulario, para mostrarlos de una vez en la pantalla.

    Args:
        datos: Lo que se cargó en el formulario, ya limpio (ver datos_del_formulario).

    Returns:
        Los mensajes de error para mostrar; una lista vacía si está todo bien.
    """
    errores = []

    # Identificación: al menos uno de los dos nombres (RN-59).
    if datos.nombre_comercial is None and datos.razon_social is None:
        errores.append(MENSAJE_SIN_NOMBRE)

    # Actividad principal: obligatoria (RF-03).
    if datos.actividad_id is None:
        errores.append(MENSAJE_SIN_ACTIVIDAD)

    # Dirección propia completa (RF-03). La base también la exige (NOT NULL), pero desde acá
    # el mensaje dice qué falta, en lugar de un error técnico.
    if datos.calle is None:
        errores.append(MENSAJE_SIN_CALLE)
    if datos.numero is None:
        errores.append(MENSAJE_SIN_NUMERO)
    if datos.division_id is None:
        errores.append(MENSAJE_SIN_DIVISION)

    # Teléfono: opcional. Si se cargó, se cuentan solo los números, sin el +, los espacios,
    # los guiones ni los paréntesis: "+54 (11) 0000-0001" tiene 12.
    if datos.telefono is not None:
        digitos = sum(caracter.isdigit() for caracter in datos.telefono)
        if digitos < MINIMO_DIGITOS_TELEFONO:
            errores.append(MENSAJE_TELEFONO_CORTO)

    # Fuente: obligatoria, una sola para todo lo cargado.
    if datos.fuente_id is None:
        errores.append(MENSAJE_SIN_FUENTE)

    # Más datos: CUIT y cantidad de locales, opcionales, y las otras actividades.
    if datos.cuit is not None and not cuit_es_valido(datos.cuit):
        errores.append(MENSAJE_CUIT_INVALIDO)
    if datos.cantidad_locales is not None and datos.cantidad_locales < 1:
        errores.append(MENSAJE_LOCALES_INVALIDO)
    if datos.actividad_id in datos.adicionales_ids:
        errores.append(MENSAJE_ADICIONAL_ES_LA_PRINCIPAL)
    # Una casilla repetida no puede salir del formulario: solo si alguien cambió los valores
    # a mano. Si llegara a la base, fallaría su clave primaria con un error técnico.
    if len(set(datos.adicionales_ids)) != len(datos.adicionales_ids):
        errores.append(MENSAJE_OPCION_INVALIDA)

    return errores


@dataclass(frozen=True)
class EmpresaEncontrada:
    """Una empresa en la lista de resultados del buscador (pantalla 1).

    Solo lo necesario para reconocerla en la lista; el detalle está en la ficha.

    Attributes:
        id: Identificador en la tabla empresa.
        nombre: El nombre comercial o, si no tiene, la razón social.
        razon_social: El nombre legal, o None. Se muestra si es distinto del nombre.
        avance: Hasta dónde llegó la investigación (identificado, verificado, relevado, descartado).
        division: Partido, comuna o localidad de su dirección propia, o None si no tiene.
        actividad: Su actividad productiva principal, o None si no tiene.
    """

    id: int
    nombre: str
    razon_social: str | None
    avance: str
    division: str | None
    actividad: str | None


@dataclass(frozen=True)
class Opcion:
    """Una opción de una lista del formulario de alta: una actividad, una división o una fuente.

    Attributes:
        id: Identificador en su tabla. Es lo que se guarda.
        nombre: Lo que se muestra en pantalla.
    """

    id: int
    nombre: str
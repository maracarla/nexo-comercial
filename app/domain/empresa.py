"""Reglas de una empresa que no dependen de la base ni de la pantalla.

Por ahora, las de la pantalla 1: el CUIT y los nombres del alta manual, y cómo se ve una empresa
en la lista del buscador. Son reglas puras: reciben datos y responden, sin consultar nada.
Por eso se prueban sin base de datos.
"""

from dataclasses import dataclass

# Pesos del dígito verificador del CUIT, uno por cada uno de los 10 primeros dígitos.
# Es el algoritmo público de ARCA (ex AFIP), llamado "módulo 11".
_PESOS_CUIT = (5, 4, 3, 2, 7, 6, 5, 4, 3, 2)

MENSAJE_CUIT_INVALIDO = "El CUIT no es válido: revisá los 11 números."
MENSAJE_SIN_NOMBRE = "Completá el nombre comercial o la razón social."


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


def errores_del_alta(
    nombre_comercial: str | None, razon_social: str | None, cuit: str | None
) -> list[str]:
    """Revisa las reglas del alta manual que no necesitan consultar la base.

    Las que sí la necesitan (CUIT repetido, empresas parecidas) las controla la capa de
    aplicación. Devuelve todos los errores juntos, para mostrarlos de una vez en la pantalla.

    Args:
        nombre_comercial: El nombre con el que opera, o None.
        razon_social: El nombre legal, o None.
        cuit: El CUIT ya normalizado, o None si no se informó (es opcional).

    Returns:
        Los mensajes de error para mostrar; una lista vacía si está todo bien.
    """
    errores = []
    if not (nombre_comercial or "").strip() and not (razon_social or "").strip():
        errores.append(MENSAJE_SIN_NOMBRE)
    if cuit is not None and not cuit_es_valido(cuit):
        errores.append(MENSAJE_CUIT_INVALIDO)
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

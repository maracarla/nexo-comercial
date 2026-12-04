"""Control de la sesión en cada pedido protegido: los dos relojes y el usuario.

La sesión vive en una cookie firmada (SessionMiddleware, configurado en main.py).
Guarda solo el id del usuario y dos horas, en segundos desde 1970 (time.time()):
cuándo se inició y cuándo fue la última actividad.
"""

import time

from fastapi import Request

from app.application import acceso
from app.domain.usuario import Usuario

# Cuánto puede durar la sesión sin actividad, y en total.
INACTIVIDAD_MAXIMA_SEGUNDOS = 30 * 60
DURACION_MAXIMA_SEGUNDOS = 8 * 60 * 60

# Claves dentro de la sesión.
_USUARIO_ID = "usuario_id"
_INICIO = "inicio"
_ULTIMA_ACTIVIDAD = "ultima_actividad"


class SesionRequeridaError(Exception):
    """No hay una sesión válida: main.py la convierte en una redirección a /login."""


def abrir_sesion(request: Request, usuario: Usuario) -> None:
    """Arma la sesión de cero para un usuario que acaba de iniciar sesión.

    Args:
        request: El pedido, con la sesión del middleware.
        usuario: El usuario que pasó el inicio de sesión.
    """
    ahora = time.time()
    request.session.clear()
    request.session[_USUARIO_ID] = usuario.id
    request.session[_INICIO] = ahora
    request.session[_ULTIMA_ACTIVIDAD] = ahora


def cerrar_sesion(request: Request) -> None:
    """Borra la sesión: el middleware le indica al navegador que descarte la cookie.

    Args:
        request: El pedido, con la sesión del middleware.
    """
    request.session.clear()


def usuario_actual(request: Request) -> Usuario:
    """Devuelve el usuario de la sesión, si la sesión es válida. Se usa en cada pedido protegido.

    Args:
        request: El pedido, con la sesión del middleware.

    Returns:
        El usuario, activo y con el rol Gerente.

    Raises:
        SesionRequeridaError: Si no hay sesión, si venció alguno de los dos relojes
            o si el usuario ya no puede entrar. En todos los casos, la sesión se borra.
    """
    sesion = request.session
    usuario_id = sesion.get(_USUARIO_ID)
    inicio = sesion.get(_INICIO)
    ultima_actividad = sesion.get(_ULTIMA_ACTIVIDAD)
    ahora = time.time()

    sesion_valida = (
        usuario_id is not None
        and inicio is not None
        and ultima_actividad is not None
        and ahora - inicio <= DURACION_MAXIMA_SEGUNDOS
        and ahora - ultima_actividad <= INACTIVIDAD_MAXIMA_SEGUNDOS
    )
    usuario = acceso.usuario_que_puede_entrar(usuario_id) if sesion_valida else None
    if usuario is None:
        sesion.clear()
        raise SesionRequeridaError("No hay una sesión válida.")

    # Modificar la sesión hace que el middleware la vuelva a firmar con la hora nueva:
    # así se renuevan los 30 minutos de inactividad.
    sesion[_ULTIMA_ACTIVIDAD] = ahora
    return usuario
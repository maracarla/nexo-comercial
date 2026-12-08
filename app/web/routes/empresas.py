"""Pantalla 1: buscar o agregar una empresa."""

from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.application import empresas
from app.domain.usuario import Usuario
from app.web.rendering import templates
from app.web.sesion import usuario_actual

router = APIRouter()


@router.get("/empresas", response_class=HTMLResponse)
def buscar_empresas(
    request: Request,
    usuario: Annotated[Usuario, Depends(usuario_actual)],
    q: str = "",
):
    """El buscador. Sin texto, muestra solo el campo; con texto, también los resultados.

    La búsqueda va en la dirección (/empresas?q=alfa), con GET: así se puede volver atrás,
    recargar o guardar el enlace de una búsqueda.
    """
    texto = q.strip()
    return templates.TemplateResponse(
        request,
        "empresas.html",
        {
            "usuario": usuario,
            "seccion": "empresas",
            "q": texto,
            "muy_corto": 0 < len(texto) < empresas.LARGO_MINIMO_BUSQUEDA,
            "buscado": len(texto) >= empresas.LARGO_MINIMO_BUSQUEDA,
            "resultados": empresas.buscar(texto),
        },
    )


# ---------------------------------------------------------------------------------------------
# Alta manual (pantalla 1, parte 2)
# ---------------------------------------------------------------------------------------------
# Las rutas son def y no async def: psycopg bloquea mientras espera a la base, y con def
# FastAPI atiende cada pedido en un hilo aparte, sin frenar a los demás.


@router.get("/empresas/nueva", response_class=HTMLResponse)
def formulario_de_alta(
    request: Request,
    usuario: Annotated[Usuario, Depends(usuario_actual)],
    nombre: str = "",
    agregada: str = "",
):
    """El formulario de alta: vacío, o con el nombre ya cargado si se llega desde el buscador.

    Después de un alta exitosa se vuelve acá con ?agregada=<id>, para mostrar el aviso con el
    formulario vacío ("Agregar otra"). agregada es texto y no número: si alguien escribe otra
    cosa a mano, se ignora, en lugar de que FastAPI responda un error en JSON.
    """
    opciones = empresas.opciones_del_formulario(usuario.id)
    valores = {"nombre_comercial": nombre.strip()}
    if opciones.fuente_por_defecto is not None:
        valores["fuente_id"] = str(opciones.fuente_por_defecto)
    nombre_agregada = empresas.nombre_de_empresa(int(agregada)) if agregada.isdigit() else None
    return _pantalla_alta(request, usuario, opciones, valores, nombre_agregada=nombre_agregada)


@router.post("/empresas", response_class=HTMLResponse)
def agregar_empresa(
    request: Request,
    usuario: Annotated[Usuario, Depends(usuario_actual)],
    # Todos los campos son texto, con "" si no llegan: un campo vacío no es un error de
    # FastAPI, es algo que revisan las reglas del alta (domain/).
    nombre_comercial: Annotated[str, Form()] = "",
    razon_social: Annotated[str, Form()] = "",
    actividad_id: Annotated[str, Form()] = "",
    calle: Annotated[str, Form()] = "",
    numero: Annotated[str, Form()] = "",
    division_id: Annotated[str, Form()] = "",
    telefono: Annotated[str, Form()] = "",
    web: Annotated[str, Form()] = "",
    fuente_id: Annotated[str, Form()] = "",
    cuit: Annotated[str, Form()] = "",
    cantidad_locales: Annotated[str, Form()] = "",
    # Las casillas marcadas llegan como varios valores con el mismo nombre: una lista.
    # None (y no []) como valor por defecto: una lista como valor por defecto se comparte
    # entre llamadas, un error clásico de Python.
    adicionales: Annotated[list[str] | None, Form()] = None,
):
    """Recibe el formulario de alta y guarda la empresa.

    Si se creó, redirige al formulario vacío con el aviso (Post/Redirect/Get: recargar la
    página no vuelve a enviar el formulario ni crea la empresa dos veces). Si no, vuelve a
    mostrar el formulario con lo que se escribió y los mensajes: 409 si el CUIT ya existe,
    422 para los demás errores.
    """
    campos = {
        "nombre_comercial": nombre_comercial,
        "razon_social": razon_social,
        "actividad_id": actividad_id,
        "calle": calle,
        "numero": numero,
        "division_id": division_id,
        "telefono": telefono,
        "web": web,
        "fuente_id": fuente_id,
        "cuit": cuit,
        "cantidad_locales": cantidad_locales,
    }
    marcadas = adicionales or []
    resultado = empresas.agregar(campos, marcadas, usuario.id)

    if resultado.empresa_id is not None:
        return RedirectResponse(f"/empresas/nueva?agregada={resultado.empresa_id}", status_code=303)

    # Se vuelve a mostrar lo que se ESCRIBIÓ, no los datos limpios: la persona tiene que ver
    # lo que puso para poder corregirlo.
    opciones = empresas.opciones_del_formulario(usuario.id)
    return _pantalla_alta(
        request,
        usuario,
        opciones,
        campos,
        adicionales_marcadas=set(marcadas),
        errores=resultado.errores,
        status_code=409 if resultado.cuit_repetido else 422,
    )


def _pantalla_alta(
    request: Request,
    usuario: Usuario,
    opciones,
    valores: dict[str, str],
    adicionales_marcadas: set[str] = frozenset(),
    errores: list[str] = (),
    nombre_agregada: str | None = None,
    status_code: int = 200,
):
    """Arma la pantalla del formulario de alta, con lo cargado, los errores y el aviso."""
    return templates.TemplateResponse(
        request,
        "empresa_nueva.html",
        {
            "usuario": usuario,
            "seccion": "empresas",
            "opciones": opciones,
            "valores": valores,
            "adicionales_marcadas": adicionales_marcadas,
            "errores": list(errores),
            "nombre_agregada": nombre_agregada,
        },
        status_code=status_code,
    )
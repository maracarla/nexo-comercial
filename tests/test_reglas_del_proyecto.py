"""Reglas del proyecto que el código tiene que cumplir siempre.

Estas pruebas no comprueban una funcionalidad, sino que el código siga las reglas escritas en
docs/arquitectura.md. Así, si un cambio se aparta de una regla, pytest lo marca en rojo, sin
depender de que alguien revise el código a mano.

Si una prueba de este archivo falla, hay dos caminos:
  - se corrige el código, que es lo habitual; o
  - si la regla tiene que cambiar, se cambia acá y en docs/arquitectura.md, con su porqué.
Nunca se cambia solo la prueba para que pase.
"""

import ast
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app

# La carpeta app/, armada desde la ubicación de este archivo (tests/), para que la prueba
# funcione igual sin importar desde qué carpeta se corra pytest.
CARPETA_APP = Path(__file__).resolve().parent.parent / "app"

# Qué no puede importar cada capa (docs/arquitectura.md, sección 3). Se compara por el
# principio del nombre: "app.web" prohíbe también "app.web.sesion", "app.web.routes", etc.
#   - domain/ es puro: no depende de ninguna otra parte, ni de la configuración.
#   - application/ ordena los pasos: usa domain/ e infrastructure/, nunca la web.
#   - infrastructure/ habla con las herramientas: no sabe de casos de uso ni de pantallas.
#   - web/ llama a application/, nunca directo a la base.
IMPORTACIONES_PROHIBIDAS = {
    "domain": ("app.application", "app.infrastructure", "app.web", "app.config"),
    "application": ("app.web",),
    "infrastructure": ("app.application", "app.web"),
    "web": ("app.infrastructure",),
}

# Excepción documentada en docs/arquitectura.md: /salud/db comprueba la conexión directo con la
# base, porque un chequeo técnico no tiene reglas de negocio. No se toma como modelo.
EXCEPCIONES_DE_CAPAS = {"web/routes/salud.py"}

# Las únicas rutas que se pueden usar sin sesión. Agregar una ruta acá es una decisión de
# seguridad: tiene que quedar escrita también en docs/arquitectura.md.
# Los archivos de /static también son públicos, pero no son rutas de la aplicación: los entrega
# StaticFiles tal cual, y por eso en static/ nunca va nada privado.
RUTAS_PUBLICAS = {"/login", "/salud", "/salud/db"}


# ---------------------------------------------------------------------------------------------
# Regla 1: cada capa importa solo lo que le corresponde
# ---------------------------------------------------------------------------------------------


def _archivos_python(carpeta: Path) -> list[Path]:
    """Todos los archivos .py de la carpeta y sus subcarpetas, en orden."""
    return sorted(carpeta.rglob("*.py"))


def _modulos_importados(archivo: Path) -> set[str]:
    """Los módulos que importa un archivo, leídos sin ejecutarlo.

    ast (abstract syntax tree) convierte el texto del código en una estructura que se puede
    recorrer, como un plan de ejecución de SQL: se ve qué hace el código sin correrlo. Así se
    encuentran los import aunque estén dentro de una función, y sin efectos secundarios.
    """
    arbol = ast.parse(archivo.read_text(encoding="utf-8"))
    modulos = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):  # import app.web.sesion
            modulos.update(alias.name for alias in nodo.names)
        elif isinstance(nodo, ast.ImportFrom) and nodo.module:  # from app.web import sesion
            modulos.add(nodo.module)
    return modulos


# parametrize corre la misma prueba una vez por capa: si falla, el nombre dice cuál
# (por ejemplo, test_cada_capa_importa_solo_lo_permitido[web]).
@pytest.mark.parametrize("capa", IMPORTACIONES_PROHIBIDAS)
def test_cada_capa_importa_solo_lo_permitido(capa):
    desvios = []
    for archivo in _archivos_python(CARPETA_APP / capa):
        ruta_relativa = archivo.relative_to(CARPETA_APP).as_posix()
        if ruta_relativa in EXCEPCIONES_DE_CAPAS:
            continue
        for modulo in _modulos_importados(archivo):
            if modulo.startswith(IMPORTACIONES_PROHIBIDAS[capa]):
                desvios.append(f"{ruta_relativa} importa {modulo}")
    # Se juntan todos los desvíos antes de comparar, para que el error los muestre todos
    # juntos y no solo el primero.
    assert desvios == []


# ---------------------------------------------------------------------------------------------
# Regla 2: toda ruta exige sesión, salvo las públicas
# ---------------------------------------------------------------------------------------------
# Se prueba el comportamiento, no cómo está escrito el código: sin sesión, cada ruta tiene que
# llevar a /login. Así no importa si la protección viene del grupo de rutas protegidas de
# main.py o de la propia ruta: lo que se controla es el resultado.


def _rutas_de_la_aplicacion() -> list[tuple[str, str]]:
    """(método, dirección) de cada ruta de la aplicación.

    La lista sale de app.openapi(): la descripción de todas las rutas que FastAPI arma sola
    (la misma que muestra /docs). Funciona aunque /docs esté apagado.
    Límite: una ruta declarada con include_in_schema=False no aparece en esa descripción.

    Las direcciones con parámetros, como /empresas/{empresa_id}, se piden con un valor de
    ejemplo (/empresas/1): sin sesión, la respuesta tiene que ser la redirección igual.
    """
    rutas = []
    for direccion, metodos in app.openapi()["paths"].items():
        direccion_de_ejemplo = re.sub(r"\{[^}]+\}", "1", direccion)
        rutas.extend((metodo.upper(), direccion_de_ejemplo) for metodo in metodos)
    return rutas


def test_toda_ruta_exige_sesion_salvo_las_publicas():
    """Sin sesión, toda ruta que no sea pública tiene que llevar al inicio de sesión."""
    # Un navegador de prueba nuevo, sin cookies: es decir, sin sesión.
    # follow_redirects=False, para ver la redirección (303 a /login) y no la página de destino.
    cliente = TestClient(app, base_url="https://testserver", follow_redirects=False)
    desvios = []
    for metodo, direccion in _rutas_de_la_aplicacion():
        if direccion in RUTAS_PUBLICAS:
            continue
        respuesta = cliente.request(metodo, direccion)
        if respuesta.status_code != 303 or respuesta.headers.get("location") != "/login":
            desvios.append(f"{metodo} {direccion} respondió {respuesta.status_code} sin sesión")
    assert desvios == []


# ---------------------------------------------------------------------------------------------
# Regla 3: ningún SQL se arma pegando texto (inyección SQL, aprendizajes/inyeccion_sql.md)
# ---------------------------------------------------------------------------------------------


def _sql_armado_con_texto(llamada: ast.Call) -> bool:
    """Si el primer argumento de execute() es un SQL armado pegando texto.

    Lo correcto es un texto fijo con %s y los valores aparte:
        connection.execute("SELECT ... WHERE id = %s", (empresa_id,))
    Lo que se marca como desvío:
        connection.execute(f"SELECT ... WHERE id = {empresa_id}")
        connection.execute("SELECT ... WHERE id = " + empresa_id)
        connection.execute("SELECT ... WHERE id = %s" % empresa_id)
        connection.execute("SELECT ... WHERE id = {}".format(empresa_id))
    """
    if not llamada.args:
        return False
    sql = llamada.args[0]
    if isinstance(sql, ast.JoinedStr):  # f"..."
        return True
    if isinstance(sql, ast.BinOp) and isinstance(sql.op, (ast.Add, ast.Mod)):  # + o %
        return True
    return (  # "...".format(...)
        isinstance(sql, ast.Call)
        and isinstance(sql.func, ast.Attribute)
        and sql.func.attr == "format"
    )


def test_ningun_sql_se_arma_pegando_texto():
    desvios = []
    for archivo in _archivos_python(CARPETA_APP):
        arbol = ast.parse(archivo.read_text(encoding="utf-8"))
        for nodo in ast.walk(arbol):
            # Cualquier llamada a algo.execute(...): connection.execute o cursor.execute.
            if (
                isinstance(nodo, ast.Call)
                and isinstance(nodo.func, ast.Attribute)
                and nodo.func.attr == "execute"
                and _sql_armado_con_texto(nodo)
            ):
                ruta_relativa = archivo.relative_to(CARPETA_APP).as_posix()
                desvios.append(f"{ruta_relativa}, línea {nodo.lineno}")
    assert desvios == []

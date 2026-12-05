"""Casos de uso de las empresas (pantalla 1: buscar o agregar)."""

from app.domain.empresa import EmpresaEncontrada
from app.infrastructure.database import empresas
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

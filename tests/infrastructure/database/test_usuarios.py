"""Pruebas de las consultas de usuarios contra la base de desarrollo (Neon).

Se marcan integration: corren solo contra la rama desarrollo, nunca contra producción.
Usan los usuarios que carga 004 (gerente1 y gerente2) y no usan contraseñas.
"""

import pytest

from app.infrastructure.database import usuarios
from app.infrastructure.database.connection import get_connection

# Marca todas las pruebas de este archivo como de integración.
pytestmark = pytest.mark.integration


def test_gerente1_tiene_sus_dos_roles_y_un_hash_argon2id():
    with get_connection() as connection:
        encontrado = usuarios.buscar_para_inicio_de_sesion(connection, "gerente1")

    assert encontrado is not None
    usuario, hash_contrasena = encontrado
    assert usuario.roles == frozenset({"Gerente", "Administrador"})
    assert usuario.puede_entrar()
    assert hash_contrasena is not None
    assert hash_contrasena.startswith("$argon2id$")


def test_buscar_por_id_devuelve_el_mismo_usuario_sin_el_hash():
    with get_connection() as connection:
        usuario, _ = usuarios.buscar_para_inicio_de_sesion(connection, "gerente2")
        por_id = usuarios.buscar_por_id(connection, usuario.id)

    assert por_id == usuario
    assert not hasattr(por_id, "hash_contrasena")


def test_usuario_inexistente_no_devuelve_nada():
    with get_connection() as connection:
        assert usuarios.buscar_para_inicio_de_sesion(connection, "no_existe") is None
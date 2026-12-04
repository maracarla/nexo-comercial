from app.domain.usuario import Usuario


def _usuario(activo=True, roles=("Gerente",)):
    """Arma un usuario de prueba, activo y Gerente salvo que se indique otra cosa."""
    return Usuario(
        id=1,
        nombre="Gerente 1",
        usuario_acceso="gerente1",
        activo=activo,
        roles=frozenset(roles),
    )


def test_activo_y_gerente_puede_entrar():
    assert _usuario().puede_entrar()


def test_gerente_y_administrador_puede_entrar():
    assert _usuario(roles=("Gerente", "Administrador")).puede_entrar()


def test_inactivo_no_puede_entrar():
    assert not _usuario(activo=False).puede_entrar()


def test_sin_rol_gerente_no_puede_entrar():
    assert not _usuario(roles=("Administrador",)).puede_entrar()
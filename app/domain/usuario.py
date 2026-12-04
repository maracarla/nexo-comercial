"""Usuario de la aplicación: una persona que inicia sesión."""

from dataclasses import dataclass

ROL_GERENTE = "Gerente"


@dataclass(frozen=True)
class Usuario:
    """Una persona que usa la aplicación, sin sus credenciales.

    El hash de la contraseña no forma parte del usuario: lo usa solo la capa
    de aplicación, para verificar la contraseña al iniciar sesión.

    Attributes:
        id: Identificador en la tabla usuario.
        nombre: Nombre que se muestra en pantalla (por ejemplo, "Gerente 1").
        usuario_acceso: Nombre con el que inicia sesión (por ejemplo, "gerente1").
        activo: Falso si el usuario se dio de baja.
        roles: Nombres de los roles activos asignados al usuario.
    """

    id: int
    nombre: str
    usuario_acceso: str
    activo: bool
    roles: frozenset[str]

    def puede_entrar(self) -> bool:
        """Indica si el usuario puede usar el MVP: tiene que estar activo y tener el rol Gerente.

        Returns:
            True si puede entrar.
        """
        return self.activo and ROL_GERENTE in self.roles
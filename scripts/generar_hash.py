"""Genera el hash Argon2id de una contraseña, para cargarlo en la tabla usuario.

Uso, desde la raíz del repositorio y con el entorno virtual activado:
    python scripts/generar_hash.py

Pide la contraseña dos veces sin mostrarla y escribe el hash en la pantalla.
El hash se copia al UPDATE del SQL Editor de Neon y no se guarda en ningún archivo.
Ni la contraseña ni el hash van al repositorio, que es público.
"""

from getpass import getpass

from argon2 import PasswordHasher


def main() -> None:
    """Pide la contraseña, comprueba que se escribió igual dos veces e imprime su hash."""
    contrasena = getpass("Contraseña: ")
    confirmacion = getpass("Repetila: ")
    if not contrasena:
        raise SystemExit("La contraseña está vacía. No se generó ningún hash.")
    if contrasena != confirmacion:
        raise SystemExit("Las contraseñas no coinciden. No se generó ningún hash.")
    print(PasswordHasher().hash(contrasena))


if __name__ == "__main__":
    main()
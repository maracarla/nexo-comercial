"""Configuración común de las pruebas.

Define una clave de sesión solo para las pruebas antes de que se importe la
aplicación, porque main.py no arranca sin una. setdefault no pisa una variable
que ya exista, y load_dotenv no pisa la que se define acá: las pruebas nunca
usan la clave real del .env.
"""

import os

os.environ.setdefault("SESSION_SECRET", "clave-solo-para-pruebas")
class NexoError(Exception):
    """Base de todos los errores propios de Nexo Comercial."""


class ConfigurationError(NexoError):
    """Falta o es inválida una variable de configuración."""


class DatabaseUnavailableError(NexoError):
    """No se pudo conectar con la base de datos."""


class DatabaseQueryError(NexoError):
    """Falló una consulta a la base de datos, con la conexión ya abierta."""    

class CuitRepetidoError(NexoError):
    """Ya existe una empresa con ese CUIT.

    Es una regla del negocio, no un error técnico (docs/arquitectura.md, sección 5): la pantalla
    lo muestra como un error del formulario. Lo lanza infrastructure/ cuando la base rechaza el
    alta por la restricción UNIQUE del CUIT, que también frena dos altas simultáneas.
    """    
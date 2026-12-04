class NexoError(Exception):
    """Base de todos los errores propios de Nexo Comercial."""


class ConfigurationError(NexoError):
    """Falta o es inválida una variable de configuración."""


class DatabaseUnavailableError(NexoError):
    """No se pudo conectar con la base de datos."""


class DatabaseQueryError(NexoError):
    """Falló una consulta a la base de datos, con la conexión ya abierta."""    
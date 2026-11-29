class NexoError(Exception):
    """Base de todos los errores propios de Nexo Comercial."""


class ConfigurationError(NexoError):
    """Falta o es inválida una variable de configuración."""


class DatabaseUnavailableError(NexoError):
    """No se pudo conectar con la base de datos."""
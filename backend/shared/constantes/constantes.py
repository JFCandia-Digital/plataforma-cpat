from enum import Enum


class PermissionEnum(str, Enum):
    """Columnas de permiso de cpat.v_perfiles_permisos."""

    READ_ALL = "ver"
    CREATE = "agregar"
    UPDATE = "editar"
    DELETE = "borrar"
    REMOVE = "eliminar"
    VALIDATE_SEND = "validar_enviar"
    DOWNLOAD = "descargar"


class ModuleEnum(str, Enum):
    """Módulos del front (cpat.modulos.url_path)."""

    HOME = "home"
    TEAM = "team"
    MANAGEMENT = "management"
    RECORDS = "records"
    TRANSACTIONS = "transactions"
    REPORTS = "reportes"
    RESOURCES = "resources"
    HELP = "help"
    STATISTICS = "statistics"

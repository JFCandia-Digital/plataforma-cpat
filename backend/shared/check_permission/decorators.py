"""
check_permission.decorators
------------------------
decorators that can be used on Flask endpoints
"""

import logging
from functools import wraps
from flask import current_app, request
from flask_jwt_extended import get_jwt_identity
from backend.shared.constantes import ModuleEnum

logger = logging.getLogger(__name__)


def _jwt_identity():
    """Identidad del JWT ya verificado, o None si el request no tiene uno."""
    try:
        return get_jwt_identity()
    except RuntimeError:
        return None


def check_permission(permission, modules, default_module=None, fallback_module=None, self_param=None):
    """
    Exige `permission` en el módulo del front que hace la llamada.

    modules: un ModuleEnum o un iterable de ellos (se aceptan sus valores str).
    Ver CheckPermission.check para `modules`, `default_module` y `fallback_module`.
    self_param: nombre del argumento de la ruta que contiene un rut. Si coincide
        con la identidad del JWT, es una consulta propia y no se valida el
        permiso. El decorador debe ir debajo de @jwt_required().
    """
    # ModuleEnum(...) falla al decorar si un módulo no existe.
    modules = [modules] if isinstance(modules, str) else modules
    modules = frozenset(ModuleEnum(m).value for m in modules)
    default_module = ModuleEnum(default_module).value if default_module else None
    if default_module and default_module not in modules:
        raise ValueError(f"default_module '{default_module}' debe estar en modules")
    fallback_module = ModuleEnum(fallback_module).value if fallback_module else None
    if fallback_module and fallback_module not in modules:
        raise ValueError(f"fallback_module '{fallback_module}' debe estar en modules")

    def decorator(func):
        @wraps(func)
        def func_wrapper(*args, **kwargs):
            permission_ext = getattr(current_app, "check_permission", None)
            if permission_ext is None:
                raise RuntimeError("CheckPermission no está registrado en la app (init_app)")
            if self_param:
                identity = _jwt_identity()
                if identity and str(kwargs.get(self_param, "")).strip() == str(identity).strip():
                    logger.info(
                        f"check_permission {request.method} {request.path}: consulta propia, se omite la validación"
                    )
                    return func(*args, **kwargs)
            permission_ext.check(permission, modules, default_module, fallback_module)
            return func(*args, **kwargs)

        return func_wrapper

    return decorator

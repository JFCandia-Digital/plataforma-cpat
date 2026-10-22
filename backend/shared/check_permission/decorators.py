'''
check_permission.decorators
------------------------
decorators that can be used on Flask endpoints
'''
from functools import wraps
from flask import current_app
from backend.shared.constantes import ModuleEnum


def check_permission(permission, modules, default_module=None, fallback_module=None):
    '''
    Exige `permission` en el módulo del front que hace la llamada.

    modules: un ModuleEnum o un iterable de ellos (se aceptan sus valores str).
    Ver CheckPermission.check para `modules`, `default_module` y `fallback_module`.
    '''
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
            permission_ext = getattr(current_app, 'check_permission', None)
            if permission_ext is None:
                raise RuntimeError("CheckPermission no está registrado en la app (init_app)")
            permission_ext.check(permission, modules, default_module, fallback_module)
            return func(*args, **kwargs)
        return func_wrapper
    return decorator

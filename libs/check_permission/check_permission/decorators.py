'''
check_permission.decorators
------------------------
decorators that can be used on Flask endpoints
'''
from functools import wraps
from flask import current_app, abort

def check_permission(method='ver'):
    def decorator(func):  
        @wraps(func)
        def func_wrapper(*args, **kwargs):
            permission_ext = getattr(current_app, 'check_permission', None)
            if permission_ext:
                response, status_code = permission_ext.check(method=method)
                if status_code != 200:
                    return response, status_code
            return func(*args, **kwargs)
        return func_wrapper
    return decorator
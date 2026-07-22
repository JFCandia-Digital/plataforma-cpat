'''
check_permission.decorators
------------------------
decorators that can be used on Flask endpoints
'''
from functools import wraps
from flask import current_app, abort


class check_permission():
    """
    Decorator to check the currently user roles if have access
    to the resource / permission combination
    """
    resource = ''
    permission = ''
    request = ''

    def __init__(self, resource='', permission='', request=''):
        self.resource = resource
        self.permission = permission
        self.request = request

    def __call__(self, func):
        @wraps(func)
        def func_wrapper(*args, **kwargs):
            # Check if the user is authenticated and authorized to access the resource / permission combination
            check_permission = current_app.check_permission
            response = check_permission.check(
                self.resource, self.permission, self.request)
            if response.status_code != 200:
                # Not authenticated or not authorized, return response from authorizer
                return abort(response.status_code, response)
            # Authenticated and authorized, continue with the request
            return func(*args, **kwargs)
        return func_wrapper

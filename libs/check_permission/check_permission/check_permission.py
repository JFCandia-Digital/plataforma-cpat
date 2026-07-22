import requests


class CheckPermission():
    _authorizer_url = ''
    app = None

    def __init__(self, app=None, authorizer_url=''):
        self._authorizer_url = authorizer_url
        self.app = app
        if app is not None:
            self.init_app(self, app, authorizer_url)

    def init_app(self, app=None, authorizer_url=''):
        self.app = app
        self.app.check_permission = self
        self._authorizer_url = authorizer_url

    def check(self, resource, permission, request):
        """
        Check if the user is authenticated and authorized to access the resource / permission combination
        """
        # Check if the user is authenticated and authorized to access the resource / permission combination
        payload = {
            "resource": resource,
            "permission": permission,
        }
        headers = {
            'Content-Type': "application/json",
            'Authorization': request.headers.get('Authorization'),
            'X-OAE-ID': request.headers.get('X-OAE-ID'),
            'X-ROLE-ID': request.headers.get('X-ROLE-ID')
        }
        response = requests.request(
            "POST", self._authorizer_url, json=payload, headers=headers)
        return response

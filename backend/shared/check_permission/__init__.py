from backend.shared.check_permission.check_permission import CheckPermission
from backend.shared.check_permission.decorators import check_permission

# Instancia única para toda la app; se registra en backend/app.py.
check_permission_ext = CheckPermission()

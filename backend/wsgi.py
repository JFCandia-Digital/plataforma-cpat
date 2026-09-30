from backend.aws_env import prefer_access_keys
from backend.app import create_app

prefer_access_keys()
application = create_app()

import os
from kombu.utils.url import safequote

aws_access_key_id = str(os.getenv('AWS_ACCESS_KEY'))
aws_secret_access_key = str(os.getenv('AWS_ACCESS_SECRET'))


broker_url = 'sqs://{}:{}@'.format(safequote(aws_access_key_id),
                                   safequote(aws_secret_access_key))
result_backend = os.getenv('CELERY_BACKEND_URL', 'redis://redis:6379/1')

CELERY_BROKER_TRANSPORT_OPTIONS = {
    "region": "us-east-1",
    "polling_interval": 60,
    'sdb_persistence': False,
    'predefined_queues': {
        'celery': {
            'url': 'https://sqs.us-east-2.amazonaws.com/797394901561/celery',
            'access_key_id': aws_access_key_id,
            'secret_access_key': aws_secret_access_key
        }
    }
}

# json serializer is more secure than the default pickle
task_serializer = 'json'
accept_content = ['json']
result_serializer = 'json'

task_create_missing_queues = False

# Use UTC instead of localtime
CELERY_enable_utc = True

# Maximum retries per task
CELERY_TASK_ANNOTATIONS = {'*': {'max_retries': 3}}

# A custom property used in tasks.py:run()
CUSTOM_RETRY_DELAY = 10
CELERY_TASK_DEFAULT_QUEUE = 'celery'

#!/bin/sh

set -e

# activate our virtual environment here
. /opt/pysetup/.venv/bin/activate

# Apply migration
flask db upgrade

# You can put other setup logic here
pip install newrelic

# Evaluating passed command:
exec "$@"

#!/bin/sh

set -e

# activate our virtual environment here
. /opt/pysetup/.venv/bin/activate

# Apply migration
# cd report
# flask db upgrade
# cd ..

# You can put other setup logic here
pip install newrelic

# Evaluating passed command:
exec "$@"

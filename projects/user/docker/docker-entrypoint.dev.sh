#!/bin/sh

set -e

# activate our virtual environment here
. /opt/pysetup/.venv/bin/activate

# Apply migration
cd user
flask db upgrade
cd ..

# You can put other setup logic here

# Evaluating passed command:
exec "$@"

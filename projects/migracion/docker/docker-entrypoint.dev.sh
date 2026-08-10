#!/bin/sh

set -e

# activate our virtual environment here
. /opt/pysetup/.venv/bin/activate

# Apply migrations
cd migracion
flask db upgrade
cd ..

# You can put other setup logic here

# Evaluating passed command:
exec "$@"

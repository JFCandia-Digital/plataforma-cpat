#!/bin/sh

set -e

. /opt/pysetup/.venv/bin/activate

cd migracion
flask db upgrade
cd ..
exec "$@"

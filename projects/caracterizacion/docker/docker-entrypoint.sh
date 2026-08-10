#!/bin/sh

set -e

# activate our virtual environment here
. /opt/pysetup/.venv/bin/activate

<<<<<<<< HEAD:projects/caracterizacion/docker/docker-entrypoint.sh
========
# Apply migration
# cd report
# flask db upgrade
# cd ..

>>>>>>>> cpatmh-limpia:projects/contenido/docker/docker-entrypoint.sh
# You can put other setup logic here
pip install newrelic

# Evaluating passed command:
exec "$@"

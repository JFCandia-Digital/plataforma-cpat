#!/bin/sh
# Atajo del mismo generador del .env. No escribe otro archivo.
# Quien no tiene consola pega las llaves en scripts/env.local y corre esto igual:
# dev_up las deja como están y lo documenta en el encabezado del .env.
set -eu
root=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)
exec python3 "$root/scripts/dev_up.py" --stack prepare

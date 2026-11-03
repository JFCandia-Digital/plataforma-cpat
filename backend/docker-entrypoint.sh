#!/bin/sh
set -e
. /opt/pysetup/.venv/bin/activate
# Las llaves del .env son el acceso de quien no entra a la consola.
# Un AWS_PROFILE pegado en ese archivo no existe dentro del contenedor y tapa las llaves.
if [ -n "${AWS_ACCESS_KEY_ID:-}" ]; then
  unset AWS_PROFILE
  unset AWS_SDK_LOAD_CONFIG
fi
# Trazas OTLP → Alloy → Tempo. Logs siguen por stdout.
# Apagar en caliente: OTEL_SDK_DISABLED=true (el notebook lo deja así).
# Gunicorn forkea después de arrancar Python. Si el SDK parte en el proceso
# padre, el hilo que exporta trazas muere en el fork y el primer request de
# ese worker se queda en el lock: /health da timeout y el request
# siguiente, en un worker que ya respondió, pasa. Cada worker inicializa
# el SDK en gunicorn_conf.py (post_fork), no aquí.
# Migraciones solo en el API (RUN_MIGRATIONS=true). Los workers no lo definen.
# Equivale a Flyway al arrancar en firma: el chart 0.4.0 no tiene Job.
if [ "${RUN_MIGRATIONS:-false}" = "true" ]; then
  cd /opt/cpat/backend/modules/migracion/migrations
  python apply.py
  cd /opt/cpat
fi
if command -v opentelemetry-instrument >/dev/null 2>&1 \
   && [ "${OTEL_SDK_DISABLED:-true}" != "true" ]; then
  if [ "$1" = "gunicorn" ]; then
    exec "$@"
  fi
  exec opentelemetry-instrument "$@"
fi
exec "$@"

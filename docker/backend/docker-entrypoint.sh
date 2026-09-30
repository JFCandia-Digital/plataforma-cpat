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
if command -v opentelemetry-instrument >/dev/null 2>&1 \
   && [ "${OTEL_SDK_DISABLED:-true}" != "true" ]; then
  exec opentelemetry-instrument "$@"
fi
exec "$@"

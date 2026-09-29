#!/bin/sh
set -e
. /opt/pysetup/.venv/bin/activate
# Trazas OTLP → Alloy → Tempo. Logs siguen por stdout.
# Apagar en caliente: OTEL_SDK_DISABLED=true (el notebook lo deja así).
if command -v opentelemetry-instrument >/dev/null 2>&1 \
   && [ "${OTEL_SDK_DISABLED:-true}" != "true" ]; then
  exec opentelemetry-instrument "$@"
fi
exec "$@"

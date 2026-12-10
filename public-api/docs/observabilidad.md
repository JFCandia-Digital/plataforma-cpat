# Observabilidad de la API pública

## Logs

La API escribe a stdout **una línea JSON por evento**. En el cluster los recoge el agente de logs y quedan en
Grafana (Loki), como los del backend.

Campos de todas las líneas:

| Campo | Qué es |
|---|---|
| `time`, `level`, `name`, `message` | Hora, nivel, logger y mensaje |
| `service` | Siempre `cpat-public-api` |
| `environment` | `ENVIRONMENT` (`local`, `staging`, `production`…) |
| `request_id` | El de la petición; es el mismo `X-Request-ID` de la respuesta y `request_id` de los errores |
| `trace_id`, `span_id` | Los de OpenTelemetry (`"0"` si la telemetría está apagada o fuera de una petición) |

**Access log** (logger `public_api.access`), una línea por petición, con `method`, `path`, `query` (hasta 512
caracteres), `status`, `duration_ms`, `client_ip` y `client_id` (el `X-Client-Id`, o `invalid` si no cumple el
formato). Nivel según el status: `INFO` en 2xx/3xx/404, `WARNING` en 400, 405, 422 y 429, `ERROR` en 5xx. El
access log de uvicorn está apagado: este lo reemplaza.

El nivel mínimo se ajusta con `PUBLIC_API_LOG_LEVEL` (por defecto `INFO`).

### Buscar en Grafana

- Una petición que un usuario reporta: `{service="cpat-public-api"} | json | request_id="<request_id>"` (con el
  valor del error o del header `X-Request-ID`).
- Errores: `| json | level="ERROR"`. Rechazos por límite: `| json | status="429"`.
- Uso por aplicación: agrupa por `client_id`.

> Las etiquetas exactas de Loki dependen de cómo el agente de logs etiquete los pods: ajústalas a las del
> cluster.

### De un log a su traza

Con la telemetría encendida, cada línea trae `trace_id`. En Grafana, el data source de Loki puede definir un
*derived field* sobre `trace_id` que abre la traza en Tempo; y desde una traza, el botón de logs filtra por ese
`trace_id`.

## Trazas y métricas (OpenTelemetry)

Apagadas por defecto (`OTEL_SDK_DISABLED=true`). Al encenderlas, la API instrumenta FastAPI y envía trazas y
métricas por **OTLP HTTP** (empuja; no hay `/metrics` público).

Para encenderlas en un ambiente:

```bash
OTEL_SDK_DISABLED=false
OTEL_EXPORTER_OTLP_ENDPOINT=http://<colector>:4318   # el colector (Alloy) del cluster
```

Las demás variables estándar de OpenTelemetry (`OTEL_EXPORTER_OTLP_HEADERS`, `OTEL_RESOURCE_ATTRIBUTES`…)
también se respetan. El servicio se reporta como `cpat-public-api`, con `deployment.environment` igual a
`ENVIRONMENT`.

- Cada petición es un span, con método, ruta, status y duración. `/health` y `/ready` se excluyen.
- **Sin spans por consulta SQL:** `opentelemetry-instrumentation-sqlalchemy` todavía no soporta SQLAlchemy 2.1.
  Cuando lo haga, se agrega en `core/telemetry.py` (está comentado ahí).

## Salud

- `/health`: el proceso está vivo (no toca la base). Para el liveness probe.
- `/ready`: además, la base responde a un `SELECT 1`; si no, 503. Para el readiness probe.

## Qué mirar

| Señal | Dónde | Por qué |
|---|---|---|
| 5xx y `request_timeout` | logs (`level="ERROR"`) o trazas | La base no responde o hay consultas lentas |
| 503 `service_unavailable` | logs | Base caída, pool agotado o `statement_timeout` |
| p95 de los registros y de las transacciones por institución | trazas | Objetivo: registros bajo 300 ms; transacciones bajo 1 s |
| 429 por `client_ip` | logs | Un consumidor que necesita otro trato, o un abuso |
| Conexiones del rol `cpat_public_api` | RDS (`application_name = 'cpat-public-api'`) | El rol tiene `CONNECTION LIMIT 20` |

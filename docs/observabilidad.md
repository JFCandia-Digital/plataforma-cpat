# Observabilidad: trazas y logs enlazados

Cómo Grafana pasa de una traza a sus logs ("Logs for this trace" en Tempo), qué necesita el backend para que funcione y cómo revisarlo. La referencia general está en el README de [`eks-otel-agent`](https://github.com/digital-gob-cl/terraform-modules/tree/main/modules/eks-otel-agent#how-traces-metrics-and-logs-find-each-other) y en el de [`eks-observability`](https://github.com/digital-gob-cl/terraform-modules/tree/main/modules/eks-observability) (ADR 0053 de terraform-modules).

## Cómo se enlazan

Desde una traza, Grafana busca en Loki, cinco minutos antes y después del span:

```
{service_name="<service.name del span>"} |= "<trace_id>"
```

Es decir, líneas del mismo servicio que **contengan el trace ID en el texto**. No mira la metadata estructurada ni campos aparte: si el ID no está escrito en la línea, el enlace queda vacío.

## Las tres condiciones

| # | Condición | Dónde está en CPAT |
|---|---|---|
| 1 | `OTEL_SERVICE_NAME` con el nombre del servicio: lo llevan las trazas y las métricas de la app | values de cada servicio en `infra-ctw-cpat` (`<ambiente>/us-west-2/helm/<servicio>-values.yaml`) |
| 2 | El **mismo nombre** en la anotación del pod `resource.opentelemetry.io/service.name`: de ahí sale el `service_name` de los logs en Loki | `podAnnotations` en los mismos values |
| 3 | El **trace ID en cada línea de log**: `OTEL_PYTHON_LOG_CORRELATION=true` agrega `otelTraceID` y `otelSpanID` a cada registro, y el formato del log tiene que imprimirlos | la variable en los values; el formato, en el código (abajo) |

Si falta la 1 o la 2, el enlace busca en un `service_name` que no tiene los logs. Si falta la 3, busca bien pero ninguna línea tiene el ID.

## De dónde sale el formato en cada proceso

`OTEL_LOGS_EXPORTER=none`: los logs no se envían por OTLP. El agente lee el stdout de los contenedores.

| Proceso | Formato | Trace ID |
|---|---|---|
| API (`cpat-backend`, gunicorn) | `backend/shared/log_connector/log_config.yaml` | `trace_id=… span_id=… \|` antes del mensaje |
| `cpat-worker-reporte` | el mismo YAML: importa `backend.app`, que lo aplica | igual que la API |
| `cpat-worker-administracion` | el formato de OpenTelemetry, más un handler propio para los loggers `bussines` y `administracion` (`backend/workers/administracion.py`) | los dos lo imprimen |
| `cpat-worker-auditoria`, `cpat-worker-caracterizacion` | el formato por defecto de OpenTelemetry: `opentelemetry-instrument` lo pone en el logger raíz cuando nadie configuró logging | `[trace_id=… span_id=… resource.service.name=…]` |

Fuera de una traza el ID es `0`: los mensajes propios de RQ (`rq.worker`, "Job OK"), el arranque, las tareas sin span. `backend/shared/otel_log_context.py` pone `0` también cuando la instrumentación no está activa (desarrollo local, tests), para que el formato no falle con `KeyError`.

Un formato nuevo o un handler propio tiene que incluir `%(otelTraceID)s` y agregar `OtelContextFilter`. Sin eso, sus líneas no se enlazan.

## Qué no puede llevar trace ID

- Lo que no pasa por `logging`: `warnings` de Python, `Fontconfig error` de WeasyPrint, trazas impresas directo a stderr.
- Un request que no escribe ningún log: la traza existe, pero no hay líneas que mostrar.
- `/health` y `/ready`: no generan trazas (`OTEL_PYTHON_EXCLUDED_URLS`).
- Los pings a Redis y los `SELECT 1` sueltos, y las líneas de `kube-probe` y `ELB-HealthChecker` del frontend: el agente las descarta (`06_otel_agent` en `infra-ctw-cpat`).

## Cómo revisarlo

1. En Grafana, Explore con `Tempo <ambiente>`: abrir una traza de `cpat-backend` de un request que escriba logs (por ejemplo, una pantalla del administrador) y usar "Logs for this trace".
2. A mano, en `Loki <ambiente>`: `{service_name="cpat-backend"} |= "<trace_id>"`.
3. En las líneas recientes, el ID tiene que verse en el texto:

   ```
   {service_name="cpat-backend"} |~ "trace_id=[0-9a-f]{32}"
   ```

   Si no aparece ninguna, revisar las tres condiciones: el nombre en los values, la variable y el formato del proceso.

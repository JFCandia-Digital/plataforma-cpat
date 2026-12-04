"""OpenTelemetry: trazas y métricas por OTLP HTTP hacia Grafana. Solo con OTEL_SDK_DISABLED=false.

El destino y el nombre del servicio se leen de las variables estándar (OTEL_EXPORTER_OTLP_ENDPOINT,
OTEL_SERVICE_NAME…). No hay /metrics público: las métricas se empujan, no se exponen.
"""

from fastapi import FastAPI
from opentelemetry import metrics, trace
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from public_api.core.config import Settings
from public_api.core.logging import SERVICE


def setup_telemetry(app: FastAPI, settings: Settings) -> bool:
    """Instrumenta la app. Devuelve si quedó activa."""
    if settings.otel_sdk_disabled:
        return False
    resource = Resource.create({SERVICE_NAME: SERVICE, "deployment.environment": settings.environment})

    tracer_provider = TracerProvider(resource=resource)
    tracer_provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(tracer_provider)
    metrics.set_meter_provider(
        MeterProvider(resource=resource, metric_readers=[PeriodicExportingMetricReader(OTLPMetricExporter())])
    )

    # Los probes se llaman cada pocos segundos: no aportan trazas.
    FastAPIInstrumentor.instrument_app(app, excluded_urls="/health,/ready")
    # Sin trazas por consulta a la base: opentelemetry-instrumentation-sqlalchemy (0.66b2) declara soporte solo
    # para sqlalchemy < 2.1 y usamos 2.1, así que no instrumenta nada. Volver a agregarlo cuando soporte 2.1:
    #   SQLAlchemyInstrumentor().instrument(engine=engine.sync_engine)
    return True

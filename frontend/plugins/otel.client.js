import { ZoneContextManager } from '@opentelemetry/context-zone'
import { OTLPTraceExporter } from '@opentelemetry/exporter-trace-otlp-http'
import { registerInstrumentations } from '@opentelemetry/instrumentation'
import { DocumentLoadInstrumentation } from '@opentelemetry/instrumentation-document-load'
import { FetchInstrumentation } from '@opentelemetry/instrumentation-fetch'
import { XMLHttpRequestInstrumentation } from '@opentelemetry/instrumentation-xml-http-request'
import { Resource } from '@opentelemetry/resources'
import { BatchSpanProcessor } from '@opentelemetry/sdk-trace-base'
import { WebTracerProvider } from '@opentelemetry/sdk-trace-web'

export default defineNuxtPlugin(() => {
    const config = useRuntimeConfig()
    if (String(config.public.OTEL_SDK_DISABLED) === 'true') return
    const endpoint = String(config.public.OTEL_EXPORTER_OTLP_ENDPOINT || '')
    if (!endpoint) return

    const base = endpoint.replace(/\/$/, '')
    const provider = new WebTracerProvider({
        resource: new Resource({
            'service.name': String(config.public.OTEL_SERVICE_NAME || 'cpat-front'),
            'deployment.environment': String(config.public.ENV || 'cert'),
            'service.namespace': 'cpat',
        }),
    })
    provider.addSpanProcessor(
        new BatchSpanProcessor(
            new OTLPTraceExporter({ url: `${base}/v1/traces` })
        )
    )
    provider.register({ contextManager: new ZoneContextManager() })
    const ignore = /\/otlp\//
    registerInstrumentations({
        instrumentations: [
            new DocumentLoadInstrumentation(),
            new FetchInstrumentation({
                ignoreUrls: [ignore],
                propagateTraceHeaderCorsUrls: /.*/,
            }),
            new XMLHttpRequestInstrumentation({
                ignoreUrls: [ignore],
                propagateTraceHeaderCorsUrls: /.*/,
            }),
        ],
    })
})

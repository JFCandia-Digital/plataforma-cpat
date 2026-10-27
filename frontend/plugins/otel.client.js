import { OTLPTraceExporter } from '@opentelemetry/exporter-trace-otlp-http'
import { registerInstrumentations } from '@opentelemetry/instrumentation'
import { DocumentLoadInstrumentation } from '@opentelemetry/instrumentation-document-load'
import { Resource } from '@opentelemetry/resources'
import { BatchSpanProcessor } from '@opentelemetry/sdk-trace-base'
import { WebTracerProvider } from '@opentelemetry/sdk-trace-web'

function traceUrl(endpoint) {
    const base = String(endpoint || '').replace(/\/$/, '')
    if (!base) return ''
    if (/^https?:\/\//.test(base)) return `${base}/v1/traces`
    const path = base.startsWith('/') ? base : `/${base}`
    return `${window.location.origin}${path}/v1/traces`
}

export default defineNuxtPlugin(() => {
    // Constantes de vite.define (nuxt.config.ts)
    if (!__OTEL_ENABLED__) return
    const url = traceUrl(__OTEL_ENDPOINT__)
    if (!url) return

    let provider
    try {
        provider = new WebTracerProvider({
            resource: new Resource({
                'service.name': __OTEL_SERVICE_NAME__,
                'deployment.environment': __CPAT_ENV__,
                'service.namespace': 'cpat',
            }),
        })
        provider.addSpanProcessor(
            new BatchSpanProcessor(new OTLPTraceExporter({ url }))
        )
        provider.register()
        registerInstrumentations({
            instrumentations: [new DocumentLoadInstrumentation()],
        })
    } catch (err) {
        console.warn('OpenTelemetry no arrancó', err)
    }
})

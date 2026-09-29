import { ZoneContextManager } from '@opentelemetry/context-zone'
import { OTLPTraceExporter } from '@opentelemetry/exporter-trace-otlp-http'
import { registerInstrumentations } from '@opentelemetry/instrumentation'
import { DocumentLoadInstrumentation } from '@opentelemetry/instrumentation-document-load'
import { FetchInstrumentation } from '@opentelemetry/instrumentation-fetch'
import { XMLHttpRequestInstrumentation } from '@opentelemetry/instrumentation-xml-http-request'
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

function escapeRegExp(value) {
    return String(value).replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
}

function apiOrigin(apiBase) {
    try {
        return new URL(String(apiBase || ''), window.location.origin).origin
    } catch {
        return window.location.origin
    }
}

export default defineNuxtPlugin(() => {
    const config = useRuntimeConfig()
    if (String(config.public.OTEL_SDK_DISABLED) === 'true') return
    const url = traceUrl(config.public.OTEL_EXPORTER_OTLP_ENDPOINT)
    if (!url) return

    let provider
    try {
        provider = new WebTracerProvider({
            resource: new Resource({
                'service.name': String(config.public.OTEL_SERVICE_NAME || 'cpat-front'),
                'deployment.environment': String(config.public.ENV || 'cert'),
                'service.namespace': 'cpat',
            }),
        })
        provider.addSpanProcessor(
            new BatchSpanProcessor(new OTLPTraceExporter({ url }))
        )
        provider.register({ contextManager: new ZoneContextManager() })
        const ignore = [
            /\/otlp\//,
            /fonts\.(googleapis|gstatic)\.com/,
            /cdnjs\.cloudflare\.com/,
            /simplemde\.com/,
            /unpkg\.com/,
            /jsdelivr\.net/,
            /amazonaws\.com/,
        ]
        const api = apiOrigin(config.public.API_BASE)
        const propagate = [new RegExp('^' + escapeRegExp(api))]
        registerInstrumentations({
            instrumentations: [
                new DocumentLoadInstrumentation(),
                new FetchInstrumentation({
                    ignoreUrls: ignore,
                    propagateTraceHeaderCorsUrls: propagate,
                }),
                new XMLHttpRequestInstrumentation({
                    ignoreUrls: ignore,
                    propagateTraceHeaderCorsUrls: propagate,
                }),
            ],
        })
    } catch (err) {
        console.warn('OpenTelemetry no arrancó', err)
    }
})

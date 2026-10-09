// https://nuxt.com/docs/api/configuration/nuxt-config
import vuetify from 'vite-plugin-vuetify'
import { fileURLToPath } from 'node:url'
import { dirname, resolve as r } from 'node:path'
import dotenv from 'dotenv'
dotenv.config()

const currentDir = dirname(fileURLToPath(import.meta.url))
const resolvePath = (path: string) => r(currentDir, path)

// Monolito cert: una sola base (API_BASE). Si no hay API_CARAC/etc., usan API_BASE.
const apiBase = process.env.API_BASE || ''

export default defineNuxtConfig({
    compatibilityDate: '2026-10-09',
    runtimeConfig: {
        public: {
            /* local || (DEV || TEST || PROD) */
            ENV: process.env.ENV || 'dev',
            /* LOCAL */
            CLAVEUNICA_CLIENT_ID_DEV: process.env.CLAVEUNICA_CLIENT_ID_DEV || '',
            LOGIN_URI_DEV: process.env.LOGIN_URI_DEV || '',
            LOGOUT_URI_DEV: process.env.LOGOUT_URI_DEV || '',
            /* DEV || TEST || PROD */
            LOGOUT_URI: process.env.LOGOUT_URI || '',
            CLAVEUNICA_CLIENT_ID: process.env.CLAVEUNICA_CLIENT_ID || '',
            LOGIN_URI: process.env.LOGIN_URI || '',
            API_CLAVE_UNICA: process.env.API_CLAVE_UNICA || '',
            API_AUTH: process.env.API_AUTH || apiBase,
            API_OAUTH: process.env.API_OAUTH || apiBase,
            API_BASE: apiBase,
            API_CARAC: process.env.API_CARAC || apiBase,
            API_USUARIOS: process.env.API_USUARIOS || apiBase,
            API_TRANSAC: process.env.API_TRANSAC || apiBase,
            API_CONTENIDOS: process.env.API_CONTENIDOS || apiBase,
            API_REPORTES: process.env.API_REPORTES || apiBase,
            API_AUDITORIA: process.env.API_AUDITORIA || apiBase,
            URL_WEB: process.env.URL_WEB || '',
            LOGOUT_WEB: process.env.LOGOUT_WEB || '',
            OTEL_SDK_DISABLED: process.env.OTEL_SDK_DISABLED || 'true',
            OTEL_EXPORTER_OTLP_ENDPOINT: process.env.OTEL_EXPORTER_OTLP_ENDPOINT || '',
            OTEL_SERVICE_NAME: process.env.OTEL_SERVICE_NAME || 'cpat-front',
        },
    },
    ssr: false,
    spaLoadingTemplate: 'spa-loading-template.html',

    css: ['@/assets/main.scss'],
    build: {
        transpile: ['vuetify', '@newrelic/browser-agent', '@opentelemetry/sdk-trace-web'],
    },
    modules: ['@pinia/nuxt'],
    pinia: {
        // Sin auto-import de stores: recordssss.store.js duplica useRecordStore y pisaría al real.
        storesDirs: [],
    },
    hooks: {
        'vite:extendConfig': (config) => {
            config.plugins.push(
                vuetify({
                    styles: { configFile: resolvePath('./settings.scss') },
                })
            )
        },
    },
    vite: {
        optimizeDeps: {
            // Pre-empaquetadas al arrancar: si Vite las descubre a mitad de /auth/callback recarga la página y se pierde el token.
            include: [
                '@newrelic/browser-agent',
                '@iconify/vue',
                '@opentelemetry/exporter-trace-otlp-http',
                '@opentelemetry/instrumentation',
                '@opentelemetry/instrumentation-document-load',
                '@opentelemetry/resources',
                '@opentelemetry/sdk-trace-base',
                '@tato30/vue-pdf',
                '@vueup/vue-quill',
                'axios',
                'chart.js',
                'chart.js/auto',
                'moment',
                'moment-timezone',
                'vuedraggable',
                'vue-json-pretty',
                'vue-json-excel3',
            ],
        },
        css: {
            preprocessorOptions: {
                scss: {
                    quietDeps: true,
                    // Los SFC hacen @use './settings' desde cualquier carpeta; la API moderna de Sass ya no resuelve desde el cwd.
                    loadPaths: [currentDir],
                },
            },
        },
        server: {
            hmr: {
                clientPort: 3000
            }
        }
    },
})

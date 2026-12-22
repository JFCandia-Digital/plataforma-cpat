// https://nuxt.com/docs/api/configuration/nuxt-config
import vuetify from 'vite-plugin-vuetify'
import { fileURLToPath } from 'node:url'
import { dirname, resolve as r } from 'node:path'
import dotenv from 'dotenv'
dotenv.config()

const currentDir = dirname(fileURLToPath(import.meta.url))
const resolvePath = (path: string) => r(currentDir, path)

// El front y el API comparten host (ingress de cert): el front llama rutas relativas (utils/apiBase.js) y en
// runtimeConfig.public no va ninguna URL. En `yarn dev` estos prefijos se reenvían al API (mismos que el ingress).
const apiDev = process.env.API_DEV_PROXY || 'http://localhost:8000'
const apiPrefixes = [
    '/oauth',
    '/refresh',
    '/logout',
    '/auth/exchange',
    '/auth/local',
    '/instituciones',
    '/usuarios',
    '/perfiles',
    '/periodos',
    '/estado-periodo',
    '/contenidos',
    '/caracterizacion',
    '/ayuda',
    '/reports',
    '/transacciones',
    '/auditoria',
    '/grupos',
    '/carga-masiva',
    '/tareas-programadas',
    '/integracion',
    '/superset',
    '/actualizacion-codigos',
    '/proceso',
    '/estado-cumplimiento',
    '/preguntas',
]
// Logout de ClaveÚnica: en cert lo responde nginx (frontend/nginx.conf); en local, la regla de $development.
const claveUnicaLogout = 'https://accounts.claveunica.gob.cl/api/v1/accounts/app/logout'
const localLogout = `${claveUnicaLogout}?redirect=${encodeURIComponent('http://localhost:3000/auth/logout')}`

export default defineNuxtConfig({
    compatibilityDate: '2026-10-09',
    // Sin runtimeConfig.public: todo lo que va ahí se publica en el HTML (window.__NUXT__.config).
    $development: {
        nitro: {
            devProxy: Object.fromEntries(
                apiPrefixes.map((prefix) => [prefix, { target: `${apiDev}${prefix}`, changeOrigin: true }])
            ),
        },
        routeRules: {
            '/auth/logout-claveunica': {
                redirect: { to: localLogout, statusCode: 302 },
            },
        },
    },
    ssr: false,
    spaLoadingTemplate: 'spa-loading-template.html',
    app: {
        head: {
            htmlAttrs: { lang: 'es-CL' },
            title: 'Catálogo de Procedimientos administrativos y tramitaciones',
        },
    },

    css: ['@/assets/main.scss'],
    build: {
        transpile: ['vuetify', '@newrelic/browser-agent', '@opentelemetry/sdk-trace-web'],
    },
    modules: ['@pinia/nuxt'],
    pinia: {
        // Sin auto-import de stores: se importan explícitamente.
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
        // Trazas del navegador: se fijan al compilar (.env.cert las prende), no viajan en runtimeConfig.public
        define: {
            __OTEL_ENABLED__: JSON.stringify(process.env.OTEL_SDK_DISABLED === 'false'),
            __OTEL_ENDPOINT__: JSON.stringify(process.env.OTEL_EXPORTER_OTLP_ENDPOINT || '/otlp'),
            __OTEL_SERVICE_NAME__: JSON.stringify(process.env.OTEL_SERVICE_NAME || 'cpat-frontend'),
            __CPAT_ENV__: JSON.stringify(process.env.ENV || 'dev'),
            // Destino final tras el logout de ClaveÚnica; se fija al compilar como las demás constantes.
            __LOGOUT_WEB__: JSON.stringify(process.env.LOGOUT_WEB || ''),
        },
        optimizeDeps: {
            // Pre-empaquetadas al arrancar: si Vite las descubre a mitad de /auth/waiting recarga la página y se pierde el token.
            include: [
                '@newrelic/browser-agent',
                '@iconify/vue',
                '@opentelemetry/core',
                '@opentelemetry/exporter-trace-otlp-http',
                '@opentelemetry/instrumentation',
                '@opentelemetry/instrumentation-document-load',
                '@opentelemetry/resources',
                '@opentelemetry/sdk-trace-base',
                '@opentelemetry/semantic-conventions',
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
                clientPort: 3000,
            },
        },
    },
})

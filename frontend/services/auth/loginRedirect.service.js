/**
 *
 * Redirección al módulo autenticacion (GET /oauth).
 * ClaveÚnica vuelve al API; el API redirige a /auth/callback?code= (se canjea en POST /auth/exchange)
 *
 */
export const loginRedirectService = () => {
    const env = useRuntimeConfig()
    const base = (env.public.API_OAUTH || env.public.API_AUTH || env.public.API_BASE || '').replace(/\/$/, '')
    window.location.href = `${base}/oauth`
}

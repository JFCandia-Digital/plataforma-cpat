/**
 *
 * Redirección al módulo autenticacion (GET /oauth).
 * ClaveÚnica vuelve al API; el API redirige a /auth/callback?code= (se canjea en POST /auth/exchange)
 *
 */
export const loginRedirectService = () => {
    const base = API_BASE
    window.location.href = `${base}/oauth`
}

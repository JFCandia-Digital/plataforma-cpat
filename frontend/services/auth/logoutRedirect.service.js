/**
 *
 * Deslogeo de clave unica por medio de redirección
 * @returns redirecciona a pagina de logout
 *
 */
export const logoutRedirectService = () => {
    const env = useRuntimeConfig()
    revokeSession(env)
    const url = env.public.API_CLAVE_UNICA + '/api/v1/accounts/app/logout'
    const redirect = env.public.ENV != 'local' ? env.public.LOGOUT_URI : env.public.LOGOUT_URI_DEV
    window.location.href = process.client && url + `?redirect=${encodeURIComponent(redirect)}`
}

/**
 * POST /logout revoca la sesión en el API: sus tokens dejan de servir aunque alguien los haya copiado.
 * keepalive: la petición termina aunque el navegador ya esté redirigiendo a ClaveÚnica.
 */
const revokeSession = (env) => {
    if (!process.client) return
    let refresh = ''
    try {
        refresh = JSON.parse(sessionStorage.getItem('session') || '{}').refresh_token || ''
    } catch {
        refresh = ''
    }
    if (!refresh) return
    const base = (env.public.API_OAUTH || env.public.API_AUTH || env.public.API_BASE || '').replace(/\/$/, '')
    fetch(`${base}/logout`, {
        method: 'POST',
        keepalive: true,
        headers: { Authorization: `Bearer ${refresh}` },
    }).catch(() => {
        /* el logout de ClaveÚnica sigue igual aunque falle la revocación */
    })
}

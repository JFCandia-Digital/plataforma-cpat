/**
 *
 * Deslogeo de clave unica por medio de redirección
 * @returns redirecciona a pagina de logout
 *
 */
export const logoutRedirectService = () => {
    if (!process.client) return
    revokeSession()
    // nginx (cert) o el proxy de `yarn dev` redirigen a ClaveÚnica, que vuelve a /auth/logout.
    // Así la URL de ClaveÚnica no queda en el código del front.
    window.location.href = '/auth/logout-claveunica'
}

/**
 * POST /logout revoca la sesión en el API: sus tokens dejan de servir aunque alguien los haya copiado.
 * keepalive: la petición termina aunque el navegador ya esté redirigiendo a ClaveÚnica.
 */
const revokeSession = () => {
    let refresh = ''
    try {
        refresh = JSON.parse(sessionStorage.getItem('session') || '{}').refresh_token || ''
    } catch {
        refresh = ''
    }
    if (!refresh) return
    fetch(`${API_BASE}/logout`, {
        method: 'POST',
        keepalive: true,
        headers: { Authorization: `Bearer ${refresh}` },
    }).catch(() => {
        /* el logout de ClaveÚnica sigue igual aunque falle la revocación */
    })
}

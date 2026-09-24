/**
 *
 * Deslogeo de clave unica por medio de redirección
 * @returns redirecciona a pagina de logout
 *
 */
export const logoutRedirectService = () => {
    const env = useRuntimeConfig()
    const url = env.public.API_CLAVE_UNICA + '/api/v1/accounts/app/logout'
    const redirect = env.public.ENV != 'local' ? env.public.LOGOUT_URI : env.public.LOGOUT_URI_DEV
    window.location.href = process.client && url + `?redirect=${encodeURIComponent(redirect)}`
}

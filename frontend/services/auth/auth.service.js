import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 * Solicitud de datos del usuario
 * @returns objeto con nombre y rut */

export const getUserInfoService = (rut) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = `${env.public.API_USUARIOS}/usuarios/${rut}`
    const config = {
        headers: sessionAuthHeaders(),
    }
    return {
        call: axios.get(url, config),
        controller,
    }
}

/**
 * POST /auth/exchange: canjea el código de un solo uso que deja /callback/claveunica en la URL.
 * @returns { access_token, refresh_token, rut } */
export const exchangeCodeService = (code) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const base = (env.public.API_OAUTH || env.public.API_AUTH || env.public.API_BASE || '').replace(/\/$/, '')
    return {
        call: axios.post(`${base}/auth/exchange`, { code }),
        controller,
    }
}

/**
 * POST /refresh del módulo autenticacion (Bearer = refresh JWT).
 * Si no hay refresh_token en sesión, no llama (el access de cert dura 4 h).
 */
export const refreshTokenService = (token) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const base = (env.public.API_OAUTH || env.public.API_AUTH || env.public.API_BASE || '').replace(/\/$/, '')
    const url = `${base}/refresh`
    const config = {
        headers: {
            Authorization: `Bearer ${token}`,
            'Content-Type': 'application/json',
        },
    }

    const call = axios.post(url, {}, config)
        .then((response) => {
            if (response.status !== 200) {
                throw { status: response.status, message: 'refresh failed' }
            }
            const access = response.data?.access_token || response.data?.token
            return { ...response, data: { ...response.data, token: access } }
        })
        .catch((error) => {
            throw { status: error.response?.status, message: error.response?.data || error.message }
        })

    return { call, controller }
}

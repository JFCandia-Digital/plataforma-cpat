import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 * Solicitud de datos del usuario
 * @returns objeto con nombre y rut */

export const getUserInfoService = (rut) => {
    const controller = loadAbort()
    const url = `${API_BASE}/usuarios/${rut}`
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
    const controller = loadAbort()
    const base = API_BASE
    return {
        call: axios.post(`${base}/auth/exchange`, { code }, { withCredentials: true }),
        controller,
    }
}

/**
 * POST /refresh del módulo autenticacion (Bearer = refresh JWT).
 * Si no hay refresh_token en sesión, no llama (el access de cert dura 4 h).
 */
export const refreshTokenService = (token) => {
    const controller = loadAbort()
    const base = API_BASE
    const url = `${base}/refresh`
    const config = {
        headers: {
            Authorization: `Bearer ${token}`,
            'Content-Type': 'application/json',
        },
    }

    const call = axios
        .post(url, {}, config)
        .then((response) => {
            if (response.status !== 200) {
                throw Object.assign(new Error('refresh failed'), { status: response.status })
            }
            const access = response.data?.access_token || response.data?.token
            return { ...response, data: { ...response.data, token: access } }
        })
        .catch((error) => {
            // message puede ser el objeto de respuesta: se asigna tal cual para no convertirlo a texto.
            throw Object.assign(new Error('refresh failed'), {
                status: error.response?.status,
                message: error.response?.data || error.message,
            })
        })

    return { call, controller }
}

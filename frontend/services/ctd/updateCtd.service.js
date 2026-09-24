import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'

/**
 *
 * Actualización masiva de RNT
 * @returns
 *
 */
export const updateCtdService = (oae_id, rut, profile_id) => {
    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_CARAC + '/superset'
    const config = {
        headers: {
            'Content-Type': 'application/json',
            'oae': oae_id,
            'rut': rut,
            'perfil':`${profile_id}` ,

            'Authorization': 'Bearer ' + token,
        },
    }
    return {
        call: axios.post(url, {}, config),
        controller,
    }
}
export const updateEtapasService = (oae_id, rut, profile_id) => {
    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_CARAC + '/caracterizacion/notificador-etapa'
    const config = {
        headers: {
            'Content-Type': 'application/json',
            'oae': oae_id,
            'rut': rut,
            'perfil':`${profile_id}` ,

            'Authorization': 'Bearer ' + token,
        },
    }
    return {
        call: axios.post(url, {}, config),
        controller,
    }
}



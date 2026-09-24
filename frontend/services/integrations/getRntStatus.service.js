import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'

/**
 *
 * Actualización masiva de RNT
 * @returns
 *
 */
export const getRntStatusService = (oae_id, rut , profile_id, id) => {
    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_CARAC + '/integracion/tramites/'+ id + '/status'
    const config = {
        headers: {
            'Content-Type': 'application/json',
            'oae': oae_id,
            'rut': rut,
            'perfil': `${profile_id}`,
            'Authorization': 'Bearer ' + token,
        },
    }
    return {
        call: axios.get(url, config),
        controller,
    }
}

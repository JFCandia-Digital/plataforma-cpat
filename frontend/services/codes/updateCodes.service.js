import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'

/**
 *
 * Actualización de códigos en decodificador
 * @returns
 *
 */
export const updateCodesService = (oae_id, rut, profile_id) => {
    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    const controller = loadAbort()
    const url = API_BASE + '/actualizacion-codigos'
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
        call: axios.post(url, {}, config),
        controller,
    }
}

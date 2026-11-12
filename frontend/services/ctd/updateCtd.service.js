import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 *
 * Actualización masiva de RNT
 * @returns
 *
 */
export const updateCtdService = (oae_id, rut, profile_id) => {
    const controller = loadAbort()
    const url = API_BASE + '/superset'
    const config = { headers: sessionAuthHeaders({ json: true, oae: oae_id, rut, perfil: profile_id }) }
    return {
        call: axios.post(url, {}, config),
        controller,
    }
}
export const updateEtapasService = (oae_id, rut, profile_id) => {
    const controller = loadAbort()
    const url = API_BASE + '/caracterizacion/notificador-etapa'
    const config = { headers: sessionAuthHeaders({ json: true, oae: oae_id, rut, perfil: profile_id }) }
    return {
        call: axios.post(url, {}, config),
        controller,
    }
}

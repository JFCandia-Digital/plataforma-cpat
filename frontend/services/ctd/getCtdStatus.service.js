import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 *
 * Actualización masiva de RNT
 * @returns
 *
 */
export const getCtdStatusService = (oae_id, rut, profile_id, id) => {
    const controller = loadAbort()
    const url = API_BASE + '/superset/' + id + '/status'
    const config = { headers: sessionAuthHeaders({ oae: oae_id, rut, perfil: profile_id }) }
    return {
        call: axios.get(url, config),
        controller,
    }
}

export const getEtapasStatusService = (oae_id, rut, profile_id, id) => {
    const controller = loadAbort()
    const url = API_BASE + '/caracterizacion/notificador-etapa/' + id + '/status'
    const config = { headers: sessionAuthHeaders({ oae: oae_id, rut, perfil: profile_id }) }
    return {
        call: axios.get(url, config),
        controller,
    }
}

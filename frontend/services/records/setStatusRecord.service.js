import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
/**
 *
 * Creación de nuevo registro en catalog
 * @returns estado de creación y codigo de registro
 *
 */
export const setStatusRecords = (pa_id, oae_id, rut) => {
    const controller = loadAbort()
    const url = API_BASE + '/caracterizacion/change_pa_status'

    const config = { headers: sessionAuthHeaders({ json: true, rut }) }
    const body = { pa_id }
    return {
        call: axios.put(url, body, config),
        controller,
    }
}

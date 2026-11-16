import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 * Crear punto de recuperación
 * @returns
 *
 */
export const createBackupService = (oae_id, rut, profile_id) => {
    const controller = loadAbort()
    const url = API_BASE + '/caracterizacion/create-backup'
    const config = { headers: sessionAuthHeaders({ json: true, oae: oae_id, rut, perfil: profile_id }) }
    return {
        call: axios.post(url, {}, config),
        controller,
    }
}

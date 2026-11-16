import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
import { useSessionStore } from '~~/stores/session.store'
/**
 *
 * Solicitud de datos del usuario
 * @returns objeto con nombre y rut
 *
 */
export const getRecordsService = (oae_id, rut) => {
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const configParams =
        oae_id == '*'
            ? {
                  path: '',
                  header: sessionStore.profile.oae_id,
              }
            : { path: `/${oae_id}`, header: oae_id }

    let url = API_BASE + '/caracterizacion'
    const config = { headers: sessionAuthHeaders({ rut }) }
    return {
        call: axios.get(url + configParams.path, config),
        controller,
    }
}

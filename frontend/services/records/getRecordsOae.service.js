import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
import { useSessionStore } from '~~/stores/session.store'

/**
 *
 * Retorna una lista de OAE del cúal el RUT es admin
 * @returns objeto con nombre y rut
 *
 */
/** Admin / invitado general / invitado ministerial. Cualquier otro perfil recibe 403 NotAdminError. */
export const FILTRO_PA_PROFILE_IDS = [1, 6, 7]

export const getRecordsOAE = () => {
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const profile_id = Number(sessionStore.profile?.profile?.profile_id)
    if (!FILTRO_PA_PROFILE_IDS.includes(profile_id)) {
        return { call: Promise.resolve({ data: [] }), controller }
    }
    let url = API_BASE + '/caracterizacion/filtro-pa'

    const config = { headers: sessionAuthHeaders() }

    return {
        call: axios.get(url, config),
        controller,
    }
}

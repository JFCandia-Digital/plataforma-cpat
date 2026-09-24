import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
/**
 *
 * Solicitud de datos del usuario
 * @returns objeto con nombre y rut
 *
 */
export const getUserbyIdService = (id) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const url = env.public.API_USUARIOS + '/usuarios/' + id
    const period = sessionStore.period?.periodo_id
    const qs = period != null && period !== '' ? '?current_cpat_period=' + period : ''
    const config = {
        headers: sessionAuthHeaders(),
    }
    return {
        call: axios.get(url + qs, config),
        controller,
    }
}

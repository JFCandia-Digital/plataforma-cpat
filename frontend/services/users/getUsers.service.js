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
export const getUsersService = () => {
    const controller = loadAbort()
    const env = useRuntimeConfig()
    const sessionStore = useSessionStore()
    const period = sessionStore.period?.periodo_id
    const qs = period != null && period !== '' ? '?current_cpat_period=' + period : ''
    const url = env.public.API_USUARIOS + '/usuarios' + qs
    const config = {
        headers: sessionAuthHeaders(),
    }
    return {
        call: axios.get(url, config),
        controller,
    }
}

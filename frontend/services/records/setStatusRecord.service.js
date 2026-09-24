import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'
/**
 *
 * Creación de nuevo registro en catalog
 * @returns estado de creación y codigo de registro
 *
 */
export const setStatusRecords = (pa_id, oae_id, rut) => {
    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const url = env.public.API_CARAC + '/caracterizacion/change_pa_status'
  
    const config = {
        headers: {
            'Content-Type': 'application/json',
            'oae': `${sessionStore.profile.oae_id }`,
            'rut': rut,
            'Authorization': 'Bearer ' + token,
            'perfil':`${sessionStore.profile?.profile?.profile_id }`,
        },
    }
    const body = { pa_id }
    return {
        call: axios.put(url, body, config),
        controller,
    }
}

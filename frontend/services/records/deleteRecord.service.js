import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'
/**
 *
 * Creación de nuevo registro en catalog
 * @returns estado de creación y codigo de registro
 *
 */
export const deleteRecordService = (oae_id, ca_id, rut) => {
    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const url = env.public.API_CARAC + '/caracterizacion/'
    const config = {
        headers: {
            'Content-Type': 'application/json',
            'oae': `${sessionStore.profile.oae_id }`,
            'rut': rut,
            'perfil':`${sessionStore.profile?.profile?.profile_id }`,
            'Authorization': 'Bearer ' + token,
        },
    }
    return {
        call: axios.delete(url + oae_id + '/' + ca_id, config),
        controller,
    }
}

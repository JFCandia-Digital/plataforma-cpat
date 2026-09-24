import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'
/**
 *
 * Obtiene opciones de select input integraciones externas
 * @returns
 *
 */
export const getOptionsService = (oae_id, rut, path) => {
    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    const sessionStore = useSessionStore()
    const profile_id= sessionStore.profile?.profile?.profile_id
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_CARAC + path
    const config = {
        headers: {
            'Content-Type': 'application/json',
            'oae': oae_id,
            'rut': rut,
            'perfil':`${profile_id}` ,
            'Authorization': 'Bearer ' + token,
        },
    }
    return {
        call: axios.get(url, config),
        controller,
    }
}

import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'
/**
 *
 * Solicitud de datos del usuario
 * @returns objeto con nombre y rut
 *
 */
export const getRecordsService = (oae_id, rut) => {

    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const configParams =
        oae_id == '*'
            ? {
                path: '',
                header: sessionStore.profile.oae_id,
            }
            : { path: `/${oae_id}`, header: oae_id }


    let url = env.public.API_CARAC + '/caracterizacion'
    const config = {
        headers: {
            'Content-Type': 'application/json',
            'oae': `${sessionStore.profile.oae_id}`,
            'rut': rut,
            'Authorization': 'Bearer ' + token,
            'perfil': `${sessionStore.profile?.profile?.profile_id}`,
        },
    }
    return {
        call: axios.get(url + configParams.path, config),
        controller,
    }
}

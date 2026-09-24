import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'
/**
 *
 * Solicitud de datos de notificaciones
 *
 */
export const getReportsUrlService = (id, params = {}) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const rut = sessionStore.user.rut
    const id_institution = sessionStore.profile.oae_id
    const profile_id= sessionStore.profile?.profile?.profile_id

    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    let queries = Object.keys(params)
        .map((key) => encodeURIComponent(key) + '=' + encodeURIComponent(params[key]))
        .join('&')
   
   
        queries = '?' + queries
   
    let url = env.public.API_REPORTES + '/reports/' + id + '/content' + queries

    const config = {
        headers: {
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + token,
            'oae': `${id_institution}`,
            'rut': `${rut}`,
            'perfil':`${profile_id}` ,

        },
    }
    return {
        call: axios.get(url, config),
        controller,
    }
}

import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'
/**
 *
 * Solicitud de datos de notificaciones
 * 
 *
 */
export const getRegistersService = (params = {}) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const rut = sessionStore.user.rut
    const id_institution = sessionStore.profile.oae_id
    
    let query_param = {...params}

    if (!!params.oae_id) {query_param.oae_id = params.oae_id.value} 

    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    
    Object.keys(query_param || {}).forEach((k) => (query_param[k] == null|| query_param[k] == '') && delete query_param[k]);

    let queries = Object.keys(query_param)
        .map((key) => encodeURIComponent(key) + '=' + encodeURIComponent(query_param[key]))
        .join('&')
   
   
        queries = '?' + queries
   
    
    let url = env.public.API_AUDITORIA + '/auditoria/registros' + queries
    
    const config = {
        headers: {
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + token,
            'oae':`${id_institution}` ,
            'rut':`${rut}`,
            'perfil':`${sessionStore.profile?.profile?.profile_id }`,

        },
    }
    return {
        call: axios.get(url , config),
        controller,
    }
}

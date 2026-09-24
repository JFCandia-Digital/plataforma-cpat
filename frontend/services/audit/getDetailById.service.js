import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'
/**
 *
 * Solicitud de datos de notificaciones
 * 
 *
 */
export const getDetailByIdService = (id) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const rut = sessionStore.user.rut
    const id_institution = sessionStore.profile.oae_id

    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    let url = env.public.API_AUDITORIA + '/auditoria/registros/detalle?registro_id='+id
    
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

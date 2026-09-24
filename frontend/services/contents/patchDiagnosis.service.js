import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'

/**
 *
 * Solicitud de datos de notificaciones
 * 
 *
 */
export const patchDiagnosisService = (body) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const rut = sessionStore.user.rut
    const id_institution = sessionStore.profile.oae_id
    const profile_id= sessionStore.profile?.profile?.profile_id
 
    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    let url = env.public.API_CONTENIDOS + '/contenidos/diagnostico/' + body.id
    
    const config = {
        headers: {
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + token,
            'oae':`${id_institution}` ,
            'rut':`${rut}`,
            'perfil':`${profile_id}` ,
        },
    }
    return {
        call: axios.patch(url , body, config),
        controller,
    }
}

import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'
/**
 *
 * Solicitud de datos de notificaciones
 * 
 *
 */
export const deleteInstructionService = (id) => {
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const id_institution = sessionStore.profile.oae_id
    const rut = sessionStore.user.rut
    const profile_id= sessionStore.profile?.profile?.profile_id
    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    let url = API_BASE + '/contenidos/ayuda/'+id
    
    const config = {
        headers: {
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + token,
            'oae':`${id_institution}` ,
            'rut': `${rut}` ,
            'perfil': profile_id
        },
    }
    return {
        call: axios.delete(url , config),
        controller,
    }
}

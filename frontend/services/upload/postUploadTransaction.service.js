import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'
/**
 *
 * Solicitud de datos de notificaciones
 * 
 *
 */
export const postUploadTransactionService = (filename  ,oae) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const rut = sessionStore.user.rut
    const id_institution = sessionStore.profile.oae_id
    const profile_id= sessionStore.profile?.profile?.profile_id
    
    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    let url = env.public.API_USUARIOS + '/carga-masiva/caracterizacion'
    
    const config = {
        headers: {
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + token,
            'oae':`${id_institution}` ,
            'rut': `${rut}` ,
            'perfil':`${profile_id}` ,
        },
    }
    const body={
        archivo: filename,
        oae_id:oae
    }
    return {
        call: axios.post(url , body, config),
        controller,
    }
}

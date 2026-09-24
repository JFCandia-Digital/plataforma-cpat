import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'
/**
 *
 * Eliminar tareas programadas
 * 
 *
 */
export const deleteScheduledTasksService = (id) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const id_institution = sessionStore.profile.oae_id
    const profile_id= sessionStore.profile?.profile?.profile_id       
    const rut = sessionStore.user.rut
    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    let url = env.public.API_USUARIOS + '/tareas-programadas/tareas/'+id
    
    const config = {
        headers: {
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + token,
            'oae':`${id_institution}` ,
            'rut': `${rut}` ,
            'perfil':`${profile_id}` ,

        },
    }
    return {
        call: axios.delete(url , config),
        controller,
    }
}

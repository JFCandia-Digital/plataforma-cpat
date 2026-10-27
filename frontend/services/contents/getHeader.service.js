import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'
/**
 *
 * Solicitud de datos de notificaciones
 * 
 *
 */
export const getHeader = (id) => {
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const rut = sessionStore.user.rut
    const id_institution = sessionStore.profile.oae_id
    const profile_id= sessionStore.profile?.profile?.profile_id       
    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    let url = API_BASE + '/contenidos/ayuda/' + id
    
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
        call: axios.get(url , config).catch((err) => {
            // console.log("error en el service")
            // console.log(err)
        }),
        controller,
    }
}

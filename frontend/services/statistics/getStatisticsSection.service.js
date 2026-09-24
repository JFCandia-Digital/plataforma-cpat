import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'
/**
 *
 * Solicitud de datos de notificaciones
 *
 */
export const getStatisticsService = (oae_id) => {

    // console.log("Llegue aca ", oae_id)

    const env = useRuntimeConfig()
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const rut = sessionStore.user.rut
    const profile_id = sessionStore.profile?.profile?.profile_id
    const path = `/reports/statistics/general/` + oae_id
    
    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    let url = env.public.API_REPORTES + path
    const config = {
        headers: {
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + token,
            'oae': `${sessionStore.profile.oae_id}`,
            'perfil': `${profile_id}`,
            'rut': `${rut}`,
        },
    }

    return {
        call: axios.get(url, config),
        controller,
    }
}

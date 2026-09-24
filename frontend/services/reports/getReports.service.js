import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'
/**
 *
 * Solicitud de datos de notificaciones
 *
 */
export const getReportsService = (hasDocument = 'true', oae_id=0, isAdmin=false) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const rut = sessionStore.user.rut
    const profile_id = sessionStore.profile?.profile?.profile_id
    const path= getFullPath(hasDocument, oae_id, isAdmin)
    
    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    let url = env.public.API_REPORTES + path

    const config = {
        headers: {
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + token,
            'oae': `${sessionStore.profile.oae_id}`,
            'rut': `${rut}`,
            'perfil': `${profile_id}`,
        },
    }

    return {
        call: axios.get(url, config),
        controller,
    }
}

const getFullPath = (document, filter, isAdmin) => {

    let initialPath = document === 'true' ? `/reports?document=${document}&cache=false` : `/reports?document=${document}`
    if (Boolean(filter)) {
          initialPath= initialPath + `&oaeId=${filter}&cache=false`

    }
    if (isAdmin) {
        initialPath= initialPath + `&isAdmin=${isAdmin}&cache=false`

  }
    return initialPath
}

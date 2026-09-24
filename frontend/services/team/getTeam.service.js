import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'
import { sessionAuthHeaders, usableOaeId } from '~~/utils/sessionAuthHeaders'
import { hasNotAccess } from '~~/helpers/access-rules'

export const getTeamService = (oae_id, rut) => {
    const sessionStore = useSessionStore()
    const currentProfile = sessionStore.currentProfile
    const controller = loadAbort()
    if (hasNotAccess(currentProfile?.name, '/grupos') || usableOaeId(oae_id) == null) {
        return { call: Promise.resolve({ data: { Items: [] } }), controller }
    }
    const env = useRuntimeConfig()
    const url = env.public.API_USUARIOS + '/grupos'
    return {
        call: axios.get(url, {
            headers: sessionAuthHeaders({ rut, oae: oae_id }),
        }),
        controller,
    }
}

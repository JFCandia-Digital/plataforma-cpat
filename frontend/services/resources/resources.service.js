import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'

export const getResourcesService = () => {
    const sessionStore = useSessionStore()
    const controller = loadAbort()

    const { currentUser, currentProfile, token, profile } = sessionStore
    const url = `${API_BASE}/contenidos/documentos`

    const config = {
        headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${token}`,
            oae: profile.oae_id,
            rut: currentUser.rut || '',
            perfil: currentProfile.profile_id || '',
        },
    }

    const sortedResources = () => {
        return axios
            .get(url, config)
            .then((response) => {
                const sortedItems = response.data.items.sort(
                    (a, b) => new Date(b.fecha_actualizacion) - new Date(a.fecha_actualizacion)
                )
                return { items: sortedItems }
            })
            .catch((err) => {
                return { items: [] }
            })
    }

    return {
        call: sortedResources(),
        controller,
    }
}

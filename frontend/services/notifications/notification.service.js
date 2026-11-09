import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'

export const getNotificationsByIdService = (id) => {
    const controller = loadAbort()
    const sessionStore = useSessionStore()

    const { currentUser, currentProfile, token, profile } = sessionStore
    const url = `${API_BASE}/contenidos/notificaciones/${id}`

    const config = {
        headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${token}`,
            oae: profile.oae_id,
            rut: currentUser.rut || '',
            perfil: currentProfile.profile_id || '',
        },
    }

    const getNotificacions = () => {
        return axios
            .get(url, config)
            .then((response) => {
                return response.data.items[0]
            })
            .catch((err) => {
                return { items: [], error: err }
            })
    }

    return {
        call: getNotificacions(),
        controller,
    }
}

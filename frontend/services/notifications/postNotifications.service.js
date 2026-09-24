import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 * Alta de notificación. Body = NotificationSchema.
 */
export const postNotificationsService = (body) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_CONTENIDOS + '/contenidos/notificaciones'
    const payload = {
        ...body,
        is_active: body?.is_active === true || body?.is_active === 'true',
        from_id: Number(body?.from_id),
        notification_level: Number(body?.notification_level),
        profiles: body?.profiles != null ? String(body.profiles) : body?.profiles,
    }
    return {
        call: axios.post(url, payload, {
            headers: sessionAuthHeaders({ json: true }),
        }),
        controller,
    }
}

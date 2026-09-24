import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 * Envío puntual. Body = SendNotificationSchema (subject, body, recipients[] string).
 */
export const sendNotificationsService = (body) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_CONTENIDOS + '/contenidos/enviar_notificacion'
    return {
        call: axios.post(url, body, {
            headers: sessionAuthHeaders({ json: true }),
        }),
        controller,
    }
}

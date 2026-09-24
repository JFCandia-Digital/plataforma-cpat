import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'
/**
 *
 * Leer data de formulario
 * @returns listado con respuestas de un formulario en especifico
 *
 */
export const getRecordAnswerService = (record_code, oae_id, rut) => {
    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const url = env.public.API_CARAC + '/caracterizacion/formulario/respuesta/'
    const config = {
        headers: {
            'Content-Type': 'application/json',
            'oae': `${sessionStore.profile.oae_id }`,
            'rut': rut,
            'perfil':`${sessionStore.profile?.profile?.profile_id }`,
            'Authorization': 'Bearer ' + token,
        },
    }
    return {
        call: axios.get(url + record_code, config),
        controller,
    }
}

import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'
/**
 *
 * Solicitud de formulario de preguntas
 * @returns objeto con preguntas del formulario de catalogo
 *
 */
export const getRecordGeneralSchemaService = (oae_id, rut) => {
    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    const env = useRuntimeConfig()
    const sessionStore = useSessionStore()
    const controller = loadAbort()
    let url = env.public.API_CARAC + '/caracterizacion/formulario/pregunta'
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
        call: axios.get(url, config),
        controller,
    }
}

import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'
/**
 *
 * Solicitud de formulario de preguntas
 * @returns objeto con preguntas del formulario de catalogo
 *
 */
export const getRecordSchemaService = (record_code, oae_id, rut) => {
    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    let base_url = env.public.API_CARAC + '/caracterizacion/formulario/pregunta/' + record_code  
    let oae_filter = window.sessionStorage.getItem('oae_filter_record')
    let url =  ([1,6,7,8].includes(sessionStore.profile?.profile?.profile_id)) ? base_url + '?oae_id_admin=' + oae_filter : base_url;

    const config = {
        headers: {
            'Content-Type': 'application/json',
            'oae': `${sessionStore.profile.oae_id }`,
            'rut': rut,
            'Authorization': 'Bearer ' + token,
            'perfil':`${sessionStore.profile?.profile?.profile_id}`,
        },
    }
    return {
        call: axios.get(url, config),
        controller,
    }
}

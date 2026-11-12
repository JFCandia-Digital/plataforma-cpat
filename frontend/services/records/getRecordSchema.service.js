import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
import { useSessionStore } from '~~/stores/session.store'
/**
 *
 * Solicitud de formulario de preguntas
 * @returns objeto con preguntas del formulario de catalogo
 *
 */
export const getRecordSchemaService = (record_code, oae_id, rut) => {
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    let base_url = API_BASE + '/caracterizacion/formulario/pregunta/' + record_code
    let oae_filter = window.sessionStorage.getItem('oae_filter_record')
    let url = [1, 6, 7, 8].includes(sessionStore.profile?.profile?.profile_id)
        ? base_url + '?oae_id_admin=' + oae_filter
        : base_url

    const config = { headers: sessionAuthHeaders({ rut }) }
    return {
        call: axios.get(url, config),
        controller,
    }
}

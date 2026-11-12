import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
import { useSessionStore } from '~~/stores/session.store'

export const deleteTransactionsService = (nombre) => {
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const id_institution = sessionStore.transactionfilter

    const url = API_BASE + '/transacciones/archivo'
    const param = '?oae_id=' + id_institution
    const config = { headers: sessionAuthHeaders() }
    return {
        call: axios.delete(url + param, config),
        controller,
    }
}

import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
import { useSessionStore } from '~~/stores/session.store'

export const getInstitutionsTransactionsService = () => {
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const id_institution = sessionStore.transactionfilter

    const url = API_BASE + '/transacciones/filtro'
    const param = '?oae_id=' + id_institution
    const config = { headers: sessionAuthHeaders() }
    return {
        call: axios.get(url + param, config),
        controller,
    }
}

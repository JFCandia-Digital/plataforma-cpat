import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'

export const deleteTransactionsService = (nombre) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const id_institution = sessionStore.transactionfilter
    const profile = sessionStore.profile.oae_id
    const profile_id= sessionStore.profile?.profile?.profile_id       

    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    const rut = sessionStore.user.rut
    const url = env.public.API_TRANSAC + '/transacciones/archivo'
    const param = '?oae_id='+id_institution
    const config = {
        headers: {
            'Content-Type': 'application/json',
            'oae': `${profile}`,
            'rut': `${rut}`,
            'perfil':`${profile_id}` ,
           
            'Authorization': 'Bearer ' + token,
        },
    }
    return {
        call: axios.delete(url  + param, config),
        controller,
    }
}

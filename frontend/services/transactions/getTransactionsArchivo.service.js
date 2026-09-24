import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'

export const getArchivosService = () => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const id_institution = sessionStore.transactionfilter
    const rut = sessionStore.user.rut
    const profile = sessionStore.profile.oae_id
    const url = env.public.API_TRANSAC + '/transacciones/archivo'
    const param = '?oae_id='+id_institution
    const profile_id= sessionStore.profile?.profile?.profile_id       

    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    const config = {
        headers: {
            'Content-Type': 'application/json',
            'oae': `${profile}`,
            'rut': `${rut}`,
            'Authorization': 'Bearer ' + token,
            'perfil':`${profile_id}` ,

        },
    }
    return {
        call: axios.get(url + param, config),
        controller,
    }
}

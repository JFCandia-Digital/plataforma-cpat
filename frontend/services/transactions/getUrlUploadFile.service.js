import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'

/**
 *
 * Solicitud de url de archivo para descarga
 * @returns url
 *
 */
export const getUrlUploadFileService = (name) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const id_institution = sessionStore.transactionfilter
    const profile = sessionStore.profile.oae_id
    const rut = sessionStore.user.rut
    const url =env.public.API_TRANSAC +'/transacciones/uploadurl'
    const param = '&oae_id='+id_institution
    const profile_id= sessionStore.profile?.profile?.profile_id       

    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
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
        call: axios.get(url + '?nombre_original=' + name + param, config),
        controller,
    }
}

export const uploadFileService = (url, file) => {
    const controller = loadAbort()
    const formData = new FormData()
    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    formData.append('file', file)
    const config = {
        headers: {
            'Content-Type': 'multipart/form-data',
        },
    }
    return {
        call: axios.put(url, formData, config),
        controller,
    }
}

export const getUploadFileStatusService = (transaction_uuid) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const profile = sessionStore.profile.oae_id

    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    const id_institution = sessionStore.transactionfilter
    const rut = sessionStore.user.rut
    const url = env.public.API_TRANSAC +'/transacciones/validacion'
    const profile_id= sessionStore.profile?.profile?.profile_id 
    const param = '&oae_id='+id_institution
    const config = {
        headers: {
            'Content-Type': 'application/json',
            'oae': `${profile}`,
            'rut': `${rut}`,
            'perfil':`${profile_id}`,
            'Authorization': 'Bearer ' + token,
        },
    }
    return {
        call: axios.get(url + '?nombre_archivo=' + transaction_uuid + param, config),
        controller,
    }
}

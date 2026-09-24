import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'
/**
 *
 * Solicitud de datos de notificaciones
 * 
 *
 */
export const getResourceUploadService = (id , format = 'pdf') => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const id_institution = sessionStore.profile.oae_id
    const rut = sessionStore.user.rut
    const profile_id= sessionStore.profile?.profile?.profile_id   
        
    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    let url = env.public.API_CONTENIDOS + '/contenidos/upload_file_url?id='+ id +'&document_type=' + format
    
    const config = {
        headers: {
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + token,
            'oae':`${id_institution}` ,
            'rut': `${rut}` ,
            'perfil':`${profile_id}` ,
        },
    }
    return {
        call: axios.get(url , config),
        controller,
    }
}

export const uploadFileService = (url, file) => {
    const controller = loadAbort()
    //const formData = new FormData()
   
    //formData.append('file', file)
    const config = {
        headers: {
           
        },
    }
    return {
        call: axios.put(url, file, config),
        controller,
    }
}
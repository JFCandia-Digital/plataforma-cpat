import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 * Edición de enunciado. Body = HelpDoc (title, content, id).
 */
export const patchInstructionService = (body) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_CONTENIDOS + '/contenidos/ayuda'
    const payload = {
        ...body,
        title: body.title ?? body.titulo,
        content: body.content ?? body.contenido,
        is_active: body.is_active !== false && body.is_active !== 'false',
    }
    return {
        call: axios.patch(url, payload, {
            headers: sessionAuthHeaders({ json: true }),
        }),
        controller,
    }
}

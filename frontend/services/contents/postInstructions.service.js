import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

function asHelpDoc(body) {
    return {
        title: body.title ?? body.titulo,
        content: body.content ?? body.contenido,
        module: body.module || 'ayuda',
        section: body.section != null ? String(body.section) : (body.pagina != null ? String(body.pagina) : ''),
        is_active: body.is_active !== false && body.is_active !== 'false',
        ...(body.id != null && Number.isFinite(Number(body.id)) ? { id: Number(body.id) } : {}),
    }
}

/**
 * Alta de enunciado. Body = HelpDoc (title, content).
 */
export const postInstructionsService = (body) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_CONTENIDOS + '/contenidos/ayuda'
    return {
        call: axios.post(url, asHelpDoc(body), {
            headers: sessionAuthHeaders({ json: true }),
        }),
        controller,
    }
}

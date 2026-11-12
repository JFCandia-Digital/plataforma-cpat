import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

export const getContent = async (id) => {
    const url = API_BASE
    const headers = sessionAuthHeaders()

    const empty = { title: '', content: '' }
    try {
        const { data } = await useFetch(`${url}/contenidos/ayuda/${id}`, {
            headers,
        })
        const items = data?.value?.items
        const first = Array.isArray(items) ? items.find((row) => row && typeof row === 'object') : null
        if (first && (first.title != null || first.content != null)) return first
        return empty
    } catch {
        return empty
    }
}

import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 * Texto de ayuda que encabeza una página (GET /contenidos/ayuda/<id>).
 * Devuelve lo mismo que useFetch: { data, pending, error, refresh }; el texto está en data.items[0].
 */
export const useHelpContent = (id) =>
    useFetch(`${API_BASE}/contenidos/ayuda/${id}`, {
        key: `help-content-${id}`,
        headers: sessionAuthHeaders(),
    })

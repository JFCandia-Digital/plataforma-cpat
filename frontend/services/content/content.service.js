/** store */
import { useSessionStore } from '~/stores/session.store'

export const getContent = async (id) => {
    const env = useRuntimeConfig()
    const sessionStore = useSessionStore()
    const url = env.public.API_CONTENIDOS;

    const headers = {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + sessionStore.token,
        'oae': `${sessionStore.profile.oae_id}`,
        'rut': `${sessionStore.user.rut}`,
        'perfil': `${sessionStore.profile?.profile?.profile_id}`,
    }

    const empty = { title: '', content: '' }
    try {
        const { data } = await useFetch(`${url}/contenidos/ayuda/${id}`, { headers });
        const items = data?.value?.items
        const first = Array.isArray(items)
            ? items.find((row) => row && typeof row === 'object')
            : null
        if (first && (first.title != null || first.content != null)) return first
        return empty
    } catch {
        return empty
    }
}
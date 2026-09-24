import { useSessionStore } from '~~/stores/session.store'

function readStoredSession() {
    if (!process.client) return {}
    try {
        return JSON.parse(sessionStorage.getItem('session') || '{}') || {}
    } catch {
        return {}
    }
}

/** oae_id usable en query/header. Evita ?oae_id=undefined (marshmallow Int → 400; sin Bearer → 401). */
export function usableOaeId(value) {
    if (value == null || value === '') return null
    if (typeof value === 'object' && value !== null && 'value' in value) {
        return usableOaeId(value.value)
    }
    const s = String(value).trim()
    if (!s || s === 'undefined' || s === 'null' || s === 'NaN') return null
    const n = Number(s)
    if (!Number.isFinite(n)) return null
    return n
}

export function sessionHasOaeAndPerfil(profile) {
    if (!profile) return false
    if (usableOaeId(profile.oae_id) == null) return false
    const pid = profile.profile?.profile_id
    return pid != null && String(pid) !== '' && String(pid) !== 'undefined'
}

/**
 * Headers que el monolito cert exige (jwt_required + webargs).
 * sessionStorage manda: Pinia a veces aún no hidrató cuando axios dispara.
 * En GET no poner Content-Type application/json: Flask lee request.json y cae.
 */
export function currentPeriodQuery() {
    try {
        const id = useSessionStore().period?.periodo_id
        if (id == null || id === '') return ''
        return `?current_cpat_period=${id}`
    } catch {
        return ''
    }
}

export function sessionAuthHeaders({ json = false, rut, oae, perfil } = {}) {
    const stored = readStoredSession()
    let pinia = { token: '', user: {}, profile: {} }
    try {
        const sessionStore = useSessionStore()
        pinia = {
            token: sessionStore.token || '',
            user: sessionStore.user || {},
            profile: sessionStore.profile || {},
        }
    } catch {
        /* Pinia aún no está; alcanza con sessionStorage */
    }

    let token = stored.token || pinia.token || ''
    if (typeof token === 'string' && token.toLowerCase().startsWith('bearer ')) {
        token = token.slice(7).trim()
    }

    const headers = {}
    if (token) headers.Authorization = 'Bearer ' + token

    const rutVal = rut ?? stored.user?.rut ?? pinia.user?.rut
    const oaeVal = usableOaeId(oae ?? stored.profile?.oae_id ?? pinia.profile?.oae_id)
    const perfilVal = perfil ?? stored.profile?.profile?.profile_id ?? pinia.profile?.profile?.profile_id
    if (rutVal !== undefined && rutVal !== null && `${rutVal}` !== '' && `${rutVal}` !== 'undefined') {
        headers.rut = String(rutVal)
    }
    if (oaeVal != null) headers.oae = String(oaeVal)
    if (perfilVal !== undefined && perfilVal !== null && `${perfilVal}` !== '' && `${perfilVal}` !== 'undefined') {
        headers.perfil = String(perfilVal)
    }
    if (json) headers['Content-Type'] = 'application/json'
    return headers
}

/** Perfiles que no arman equipo de trabajo. teamCount es del CTD (perfil 2), no un permiso. */
export const TEAMLESS_PROFILE_IDS = [1, 6]

function readClientSession() {
    if (!process.client) return null
    try {
        return JSON.parse(window.sessionStorage.getItem('session') || 'null')
    } catch {
        return null
    }
}

export function readSessionProfileId() {
    const id = readClientSession()?.profile?.profile?.profile_id
    if (id == null || id === '') return null
    const n = Number(id)
    return Number.isFinite(n) ? n : null
}

/**
 * true solo si este perfil necesita equipo de trabajo y aún no lo tiene.
 * Admin (1) e invitado general (6) no se miden por equipo: si no, gestión/registros los echan a access-denied (y esa ruta borra la sesión).
 */
export function blockedByMissingTeam(period) {
    if (TEAMLESS_PROFILE_IDS.includes(readSessionProfileId())) return false
    return period?.teamCount === 0
}

function policyHas(policies, flag) {
    if (Array.isArray(policies)) return policies.includes(flag)
    return String(policies).includes(flag)
}

export const usePolicie = (value, sessionStore = {}) => {
    if (value === '*') return true
    const session = readClientSession()
    if (!session || !session.logged) return false

    if (!session?.profile?.profile) return false

    const { policies } = session?.profile?.profile
    if (!policies) return false

    if (Object.keys(sessionStore).length) {
        if (value == 'view_transactions' && !sessionStore?.periodActive?.transacciones) {
            return true
        }
    }

    if (Array.isArray(value)) {
        return value.some((obj) => policyHas(policies, obj))
    }

    if (typeof value == 'string') {
        return policyHas(policies, value)
    }
    return false
}

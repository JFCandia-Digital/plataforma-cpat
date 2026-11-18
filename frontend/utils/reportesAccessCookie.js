/** Cookie que el navegador manda al abrir /reportes. El API sigue exigiendo el JWT. */
export function reportesAccessCookie(token, secure = false) {
    const flags = `Path=/reportes; SameSite=Lax${secure ? '; Secure' : ''}`
    if (!token) return `cpat_access=; ${flags}; Max-Age=0`
    return `cpat_access=${token}; ${flags}`
}

export function writeReportesAccessCookie(token) {
    if (typeof document === 'undefined') return
    const secure = typeof location !== 'undefined' && location.protocol === 'https:'
    document.cookie = reportesAccessCookie(token, secure)
}

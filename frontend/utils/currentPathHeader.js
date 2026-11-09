/** Ruta SPA para la cabecera `current-path` (feature/migracion; no se manda a S3). */
export function currentPathHeader(loc) {
    if (!loc) return ''
    return `${loc.pathname || ''}${loc.search || ''}${loc.hash || ''}`
}

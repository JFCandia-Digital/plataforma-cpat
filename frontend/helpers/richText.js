const ALLOWED = new Set(['a', 'p', 'br', 'strong', 'em', 'b', 'i', 'ul', 'ol', 'li', 'span'])

function safeHref(raw) {
    const url = String(raw || '').trim()
    if (!url) return ''
    if (/^(https?:|mailto:|\/)/i.test(url) && !/^(javascript|data):/i.test(url)) {
        return url.replace(/"/g, '')
    }
    return ''
}

/** HTML de fichas (recursos). Deja enlaces; saca el resto de tags para no pintar `<a href=...` crudo. */
export function safeRichText(html) {
    if (!html) return ''
    let out = String(html)
    out = out.replace(/<(script|style)\b[^>]*>[\s\S]*?<\/\1>/gi, '')
    out = out.replace(/<\/?([a-z0-9]+)(\s[^>]*)?>/gi, (full, tag) => {
        const t = String(tag).toLowerCase()
        if (!ALLOWED.has(t)) return ''
        if (t === 'br') return '<br>'
        const closing = full.startsWith('</')
        if (t === 'a') {
            if (closing) return '</a>'
            const hrefMatch = /href\s*=\s*(["'])([\s\S]*?)\1/i.exec(full)
            const href = safeHref(hrefMatch ? hrefMatch[2] : '')
            if (!href) return ''
            return `<a href="${href}" target="_blank" rel="noopener noreferrer">`
        }
        return closing ? `</${t}>` : `<${t}>`
    })
    return out.replace(/\son\w+\s*=\s*("[^"]*"|'[^']*'|[^\s>]+)/gi, '')
}

// Etiquetas que genera el editor (Quill) en contenidos, ayudas y notificaciones
const ALLOWED_TAGS = new Set([
    'p',
    'br',
    'span',
    'div',
    'strong',
    'b',
    'em',
    'i',
    'u',
    's',
    'sub',
    'sup',
    'ul',
    'ol',
    'li',
    'a',
    'h1',
    'h2',
    'h3',
    'h4',
    'h5',
    'h6',
    'blockquote',
    'pre',
    'code',
    'hr',
])
const ALLOWED_ATTRS = new Set(['class', 'style'])

function safeHref(raw) {
    const url = String(raw || '').trim()
    return /^(https?:|mailto:|\/(?!\/))/i.test(url) ? url : ''
}

function clean(node) {
    for (const child of [...node.children]) {
        const tag = child.tagName.toLowerCase()
        if (!ALLOWED_TAGS.has(tag)) {
            // script/style/iframe/svg, etc.: fuera con su contenido; el resto se reemplaza por su texto
            if (['script', 'style', 'iframe', 'object', 'embed', 'svg', 'math', 'template', 'noscript'].includes(tag)) {
                child.remove()
            } else {
                child.replaceWith(...child.childNodes)
                clean(node)
                return
            }
            continue
        }
        for (const attr of [...child.attributes]) {
            const name = attr.name.toLowerCase()
            if (tag === 'a' && name === 'href') continue
            if (!ALLOWED_ATTRS.has(name)) child.removeAttribute(attr.name)
        }
        if (tag === 'a') {
            const href = safeHref(child.getAttribute('href'))
            if (href) {
                child.setAttribute('href', href)
                child.setAttribute('target', '_blank')
                child.setAttribute('rel', 'noopener noreferrer')
            } else {
                child.removeAttribute('href')
            }
        }
        clean(child)
    }
}

/**
 * Sanea HTML guardado por los administradores antes de pintarlo con v-html.
 * DOMParser no ejecuta scripts ni carga recursos; se deja solo una lista blanca de etiquetas y atributos.
 */
export function safeRichText(html) {
    if (!html) return ''
    const doc = new DOMParser().parseFromString(String(html), 'text/html')
    clean(doc.body)
    return doc.body.innerHTML
}

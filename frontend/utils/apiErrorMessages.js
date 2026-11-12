/**
 * Extrae textos de un error axios (400/403/422) para toast y alerta en el formulario.
 * El API de periodos manda { fechas: ["..."] }; otros endpoints usan message/detail.
 */
export function apiErrorMessages(err, fallback = 'Ha habido un error') {
    const status = err?.response?.status
    let data = err?.response?.data
    if (typeof data === 'string') {
        const trimmed = data.trim()
        try {
            data = JSON.parse(trimmed)
        } catch {
            try {
                data = JSON.parse(trimmed.replaceAll("'", '"'))
            } catch {
                if (trimmed && !trimmed.startsWith('<')) return [trimmed]
                data = null
            }
        }
    }
    const out = []
    if (data && typeof data === 'object' && !Array.isArray(data)) {
        for (const val of Object.values(data)) {
            if (val == null || val === '') continue
            const text = Array.isArray(val) ? val.filter(Boolean).join(' ') : String(val)
            if (text) out.push(text)
        }
    } else if (Array.isArray(data)) {
        for (const val of data) {
            if (val) out.push(String(val))
        }
    }
    if (!out.length) {
        const suffix = status ? ` (${status})` : ''
        return [`${fallback}${suffix}`]
    }
    return out
}

export function showApiErrors(alertsStore, err, fallback) {
    const messages = apiErrorMessages(err, fallback)
    messages.forEach((text) => {
        alertsStore.setAlert({
            type: 'failed',
            text,
        })
    })
    return messages
}

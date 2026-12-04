import axios from 'axios'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
import { useSessionStore } from '~~/stores/session.store'
import { currentPathHeader } from '~~/utils/currentPathHeader'
import { writeReportesAccessCookie } from '~~/utils/reportesAccessCookie'

const AUTH_SKIP = /\/auth\/local(?:\/|$)|\/auth\/exchange(?:\/|$)|\/oauth(?:\/|$)|\/auth\/callback(?:\/|$)|\/refresh(?:\/|$)/
const S3_SKIP = /amazonaws\.com|\.s3[.-]/i

function isWrite(method) {
    return ['post', 'put', 'patch'].includes(String(method || 'get').toLowerCase())
}

function headerGet(headers, name) {
    if (!headers) return undefined
    if (typeof headers.get === 'function') return headers.get(name)
    return headers[name] ?? headers[name.toLowerCase()]
}

function headerSet(headers, name, value) {
    if (!headers || value == null || value === '') return
    if (typeof headers.set === 'function') headers.set(name, value)
    else headers[name] = value
}

function headerDel(headers, name) {
    if (!headers) return
    if (typeof headers.delete === 'function') {
        headers.delete(name)
        headers.delete(name.toLowerCase())
    } else {
        delete headers[name]
        delete headers[name.toLowerCase()]
    }
}

function applySession(config) {
    const next = sessionAuthHeaders({ json: isWrite(config.method) })
    config.headers = config.headers || {}
    headerSet(config.headers, 'Authorization', next.Authorization)
    headerSet(config.headers, 'rut', next.rut)
    headerSet(config.headers, 'oae', next.oae)
    headerSet(config.headers, 'perfil', next.perfil)
    if (!isWrite(config.method)) {
        headerDel(config.headers, 'Content-Type')
    }
}

export default defineNuxtPlugin(() => {
    if (process.client) {
        try {
            const token = JSON.parse(sessionStorage.getItem('session') || '{}').token || ''
            writeReportesAccessCookie(token)
        } catch {
            writeReportesAccessCookie('')
        }
    }

    axios.interceptors.request.use((config) => {
        const url = String(config.url || '')
        if (S3_SKIP.test(url)) return config
        config.headers = config.headers || {}
        if (process.client) {
            headerSet(config.headers, 'current-path', currentPathHeader(window.location))
        }
        if (AUTH_SKIP.test(url)) return config
        applySession(config)
        return config
    })

    let refreshWait = null
    axios.interceptors.response.use(
        (res) => res,
        async (err) => {
            const cfg = err.config
            const status = err.response?.status
            if (!cfg || cfg._cpatRetry || status !== 401) return Promise.reject(err)
            const url = String(cfg.url || '')
            if (AUTH_SKIP.test(url)) return Promise.reject(err)
            cfg._cpatRetry = true
            try {
                if (!refreshWait) {
                    refreshWait = (async () => {
                        let refresh = ''
                        try {
                            refresh = JSON.parse(sessionStorage.getItem('session') || '{}').refresh_token || ''
                        } catch {
                            refresh = ''
                        }
                        if (!refresh) throw err
                        const base = API_BASE
                        const { data } = await axios.post(
                            `${base}/refresh`,
                            {},
                            {
                                headers: {
                                    Authorization: `Bearer ${refresh}`,
                                    'Content-Type': 'application/json',
                                },
                            }
                        )
                        const next = data?.access_token || data?.token
                        if (next && process.client) {
                            const session = JSON.parse(sessionStorage.getItem('session') || '{}')
                            session.token = next
                            // /refresh rota el refresh_token: el anterior deja de servir
                            if (data?.refresh_token) session.refresh_token = data.refresh_token
                            sessionStorage.setItem('session', JSON.stringify(session))
                            try {
                                useSessionStore().setToken(next, data?.refresh_token)
                            } catch {
                                /* store no montado */
                            }
                        }
                    })().finally(() => {
                        refreshWait = null
                    })
                }
                await refreshWait
                applySession(cfg)
                if (!headerGet(cfg.headers, 'Authorization')) return Promise.reject(err)
                return axios(cfg)
            } catch {
                return Promise.reject(err)
            }
        }
    )
})

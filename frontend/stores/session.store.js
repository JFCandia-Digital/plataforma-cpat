import { defineStore } from 'pinia'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { refreshTokenService } from '~~/services/auth/auth.service'
import { writeReportesAccessCookie } from '~~/utils/reportesAccessCookie'

const [loading, callToFetch] = useFetchAndLoad()

const loadStoredSession = () => {
    if (!process.client) return null
    try {
        const raw = window.sessionStorage.getItem('session')
        if (!raw) return null
        const parsed = JSON.parse(raw)
        if (parsed && parsed.logged) {
            return { ...initial_State, ...parsed, refreshInterval: null }
        }
    } catch {
        return null
    }
    return null
}

const initial_State = {
    logged: false,
    refresh: false,
    refreshInterval: null,
    route: '/',
    user: {
        rut: null,
        dv: null,
        name: null,
        last_name: null,
        sur_last_name: null,
        short_name: null,
        email: null,
    },
    token: null,
    refresh_token: null,
    theme: 'lightTheme',
    size: 0,
    profile: {},
    profiles: [],
    transaction: {},
    transaction_filter: null,
    show_graph: true,
    content: 'one',
    upload: 'user',
    periodActive: {},
    teamOae: {},
    idRnt: '',
    auditFilter: {},
    reportsProcessing: [],
    reportsResult: [],
}

export const useSessionStore = defineStore('session', {
    state: () => ({
        session: loadStoredSession() || { ...initial_State },
    }),
    actions: {
        setSession(newSession) {
            this.session = newSession
            process.client && window.sessionStorage.setItem('session', JSON.stringify(this.session))
            writeReportesAccessCookie(newSession?.token || '')
        },
        removeSession() {
            this.stopRefreshInterval()
            this.session = initial_State
            process.client && window.sessionStorage.setItem('session', JSON.stringify(this.session))
            writeReportesAccessCookie('')
        },
        setRoute(newRoute) {
            this.session = { ...this.session, route: newRoute }
            process.client && window.sessionStorage.setItem('session', JSON.stringify(this.session))
        },
        setToken(newToken, newRefreshToken) {
            // console.log({ newToken })
            // /refresh rota el refresh_token: el anterior deja de servir, hay que guardar el nuevo
            this.session = {
                ...this.session,
                token: newToken,
                ...(newRefreshToken ? { refresh_token: newRefreshToken } : {}),
            }
            process.client && window.sessionStorage.setItem('session', JSON.stringify(this.session))
            writeReportesAccessCookie(newToken || '')
        },
        setProfile(newProfile) {
            this.session = { ...this.session, profile: newProfile }
            process.client && window.sessionStorage.setItem('session', JSON.stringify(this.session))
        },
        toggleTheme(theme) {
            this.session = { ...this.session, theme: theme }
            process.client && window.sessionStorage.setItem('session', JSON.stringify(this.session))
        },
        setLetterSize(size) {
            this.session = { ...this.session, size: size }
            process.client && window.sessionStorage.setItem('session', JSON.stringify(this.session))
        },
        setTransaction(newRole) {
            this.session = { ...this.session, transaction: newRole }
            process.client && window.sessionStorage.setItem('session', JSON.stringify(this.session))
        },
        setTransactionFilter(filter) {
            this.session = { ...this.session, transaction_filter: filter }
            process.client && window.sessionStorage.setItem('session', JSON.stringify(this.session))
        },
        setTransactionGraph(enabled) {
            this.session = { ...this.session, show_graph: enabled }
            process.client && window.sessionStorage.setItem('session', JSON.stringify(this.session))
        },
        setContent(content_tab) {
            this.session = { ...this.session, content: content_tab }
            process.client && window.sessionStorage.setItem('session', JSON.stringify(this.session))
        },
        setUpload(upload_tab) {
            this.session = { ...this.session, upload: upload_tab }
            process.client && window.sessionStorage.setItem('session', JSON.stringify(this.session))
        },
        setPeriodActive(newPeriod) {
            this.session = { ...this.session, periodActive: newPeriod }
            process.client && window.sessionStorage.setItem('session', JSON.stringify(this.session))
        },
        setTeamOae(newTeam) {
            this.session = { ...this.session, teamOae: newTeam }
            process.client && window.sessionStorage.setItem('session', JSON.stringify(this.session))
        },
        setIdRnt(id) {
            this.session = { ...this.session, idRnt: id }
            process.client && window.sessionStorage.setItem('session', JSON.stringify(this.session))
        },
        setRefresh() {
            this.session = { ...this.session, refresh: true }
            process.client && window.sessionStorage.setItem('session', JSON.stringify(this.session))
        },
        setAuditFilter(filter) {
            this.session = { ...this.session, auditFilter: filter }
            process.client && window.sessionStorage.setItem('session', JSON.stringify(this.session))
        },
        setReportsProcessing(report) {
            this.session = { ...this.session, reportsProcessing: report }
            process.client && window.sessionStorage.setItem('session', JSON.stringify(this.session))
        },
        setReportsResult(result) {
            this.session = { ...this.session, reportsResult: result }
            process.client && window.sessionStorage.setItem('session', JSON.stringify(this.session))
        },
        tokenFormatted({ token, rut, refresh_token = null }) {
            const outputSession = {
                logged: true,
                refresh: false,
                route: '/auth/callback',
                user: {
                    rut,
                    dv: null,
                    name: null,
                    last_name: null,
                    sur_last_name: null,
                    short_name: null,
                    email: null,
                },
                token,
                refresh_token,
                theme: 'lightTheme',
                size: 0,
                profile: {},
                profiles: [],
            }
            this.setSession(outputSession)
        },
        userInfoFormatted(userInfo, profile) {
            const oae_profiles = []
            const { token, theme, size, refresh_token } = this.all

            for (let i of userInfo.roles) {
                const profiles = []
                for (let p of i.perfiles) {
                    const policies = JSON.stringify(p.politicas).replaceAll('[', '{').replaceAll(']', '}').replaceAll('"', "'")

                    profiles.push({
                        profile_id: p.perfil_id,
                        name: p.nombre,
                        label: p.perfil_etiqueta,
                        policies: policies
                            .replace(/[{}']/g, '')
                            .split(',')
                            .map((item) => item.trim()),
                        is_first_login: i?.primer_ingreso,
                    })
                }

                oae_profiles.push({
                    oae_id: i.oae_id,
                    oae: i.oae,
                    profiles: profiles,
                })
            }

            const outputSession = {
                logged: true,
                refresh: false,
                route: '/auth/profile',
                user: {
                    rut: userInfo.rut,
                    dv: null,
                    name: userInfo.nombres,
                    last_name: userInfo.apellidos,
                    sur_last_name: null,
                    short_name: (userInfo.nombres.substring(0, 1) + userInfo.apellidos.substring(0, 1)).toUpperCase(),
                    email: userInfo.correo,
                },
                token,
                refresh_token,
                theme,
                size,
                profile: profile,
                profiles: oae_profiles,
            }
            this.setSession(outputSession)
            return outputSession
        },
        refreshToken() {
            if (!this.refresh_token) return true
            const fetch = async () => await callToFetch(refreshTokenService(this.refresh_token))

            const success = (data) => {
                if (data.token) this.setToken(data.token, data.refresh_token)
                return true
            }

            const failed = (error) => {
                this.removeSession()
                window.location.href = '/'
            }

            useAsync(fetch, success, failed, () => {})
        },
        startRefreshInterval() {
            // Access dura 15 min (JWT_ACCESS_TOKEN_EXPIRES); se renueva a los 13 min.
            if (!this.refresh_token || this.refreshInterval) return false
            if (this.token) this.refreshToken()
            this.refreshInterval = setInterval(
                () => {
                    if (this.refresh_token) this.refreshToken()
                },
                13 * 60 * 1000
            )
        },
        stopRefreshInterval() {
            if (!this.refreshInterval) return false
            clearInterval(this.refreshInterval)
            this.refreshInterval = null
            return true
        },
        logout() {
            // console.log("logout")
        },
    },
    getters: {
        token: (state) => state.session.token,
        refresh_token: (state) => state.session.refresh_token,
        refresh: (state) => state.session.refresh,
        currentUser: (state) => state.session.user,
        currentProfile: (state) => state.session.profile.profile,
        all() {
            return this.session
        },
        logged() {
            return this.session.logged
        },
        route() {
            return this.session.route
        },
        user() {
            return this.session.user
        },
        theme() {
            return this.session.theme
        },
        size() {
            return this.session.size
        },
        period() {
            return this.session.periodActive
        },
        team() {
            return this.session.teamOae
        },
        profile() {
            return this.session.profile
        },
        profiles() {
            return this.session.profiles
        },
        transaction() {
            return this.session.transaction
        },
        transactionfilter() {
            return this.session.transaction_filter
        },
        transactiongraph() {
            return this.session.show_graph
        },
        content() {
            return this.session.content
        },
        upload() {
            return this.session.upload
        },
        period() {
            return this.session.periodActive
        },
        idrnt() {
            return this.session.idRnt
        },
        auditfilter() {
            return this.session.auditFilter
        },
        reportsprocessing() {
            return this.session.reportsProcessing
        },
        reportsresult() {
            return this.session.reportsResult
        },
    },
})

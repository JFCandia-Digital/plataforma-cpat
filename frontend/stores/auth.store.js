import { defineStore } from 'pinia'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { refreshTokenService } from '~~/services/auth/auth.service'

const [loading, callToFetch] = useFetchAndLoad()

const initial_State = {
    token: null,
}

export const useAuthStore = defineStore('auth', {
    state: () => ({ auth: initial_State }),
    actions: {
        setToken(token) {
            this.session = { ...this.session, token }
            process.client && window.sessionStorage.setItem('session', JSON.stringify(this.session))
        },
    },
    getters: {
        currentToken: (state) => state.auth.token,
    },
})

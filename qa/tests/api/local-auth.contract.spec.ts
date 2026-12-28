import { test, expect } from '@playwright/test'
import { BACKEND_URL, IS_LOCAL } from '../support/env'
import { loginLocal, readLocalTestRut } from '../support/auth-local'

test.describe('Auth local (solo environment=local)', () => {
    test.skip(!IS_LOCAL, 'POST /auth/local solo existe en local')

    test('POST /auth/local emite token para un RUT de prueba', async ({ request }) => {
        const session = await loginLocal(request)
        expect(session.logged).toBe(true)
        expect(session.token.length).toBeGreaterThan(10)
        expect(session.profile.profile.policies.length).toBeGreaterThan(0)
    })

    test('POST /auth/local rechaza RUT vacío', async ({ request }) => {
        readLocalTestRut()
        const res = await request.post(`${BACKEND_URL}/auth/local`, { data: { rut: '' } })
        expect(res.status()).toBe(400)
    })
})

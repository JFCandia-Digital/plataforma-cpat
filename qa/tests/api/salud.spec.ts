import { test, expect } from '@playwright/test'
import { BACKEND_URL } from '../support/env'

test.describe('Salud de servicios', () => {
    test('backend /health responde ok', async ({ request }) => {
        const res = await request.get(`${BACKEND_URL}/health`)
        expect(res.status()).toBe(200)
        expect(await res.json()).toMatchObject({ status: 'ok' })
    })

    test('spec OpenAPI publicada: 3.1, v1 y licencia CC BY 4.0', async ({ request }) => {
        const res = await request.get('/openapi.json')
        expect(res.status()).toBe(200)
        const spec = await res.json()
        expect(spec.openapi).toMatch(/^3\.1/)
        expect(spec.info.version).toMatch(/^1\./)
        expect(spec.info.license.name).toBe('CC BY 4.0')
        for (const path of [
            '/api/v1/instituciones',
            '/api/v1/instituciones/{id_institucion}',
            '/api/v1/preguntas-respuestas',
            '/api/v1/registros/{registro_id}',
            '/api/v1/instituciones/id/{id_institucion}/registros',
            '/api/v1/instituciones/id/{id_institucion}/transacciones',
        ]) {
            expect(spec.paths, `falta ${path} en la spec`).toHaveProperty([path])
        }
    })
})

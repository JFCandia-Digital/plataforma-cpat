import { test, expect } from '@playwright/test'
import { expectProblem } from '../support/problem'

test.describe('Errores RFC 9457 (application/problem+json)', () => {
    test('404: institución inexistente', async ({ request }) => {
        const path = '/api/v1/instituciones/999999999'
        await expectProblem(await request.get(path), 404, 'not_found', path)
    })

    test('404: ruta inexistente bajo /api/v1', async ({ request }) => {
        const path = '/api/v1/qa-ruta-inexistente'
        await expectProblem(await request.get(path), 404, 'not_found', path)
    })

    test('422: parámetro desconocido (?page=) — no hay paginación numerada', async ({ request }) => {
        const path = '/api/v1/instituciones'
        const body = await expectProblem(await request.get(path, { params: { page: 1 } }), 422, 'validation_error', path)
        expect(body.errors.map((e: { parameter: string }) => e.parameter)).toContain('page')
    })

    test('422: limit fuera de rango (101)', async ({ request }) => {
        const path = '/api/v1/instituciones'
        await expectProblem(await request.get(path, { params: { limit: 101 } }), 422, 'validation_error', path)
    })

    test('422: /preguntas-respuestas no acepta limit', async ({ request }) => {
        const path = '/api/v1/preguntas-respuestas'
        await expectProblem(await request.get(path, { params: { limit: 1 } }), 422, 'validation_error', path)
    })

    test('422: transacciones sin anio', async ({ request }) => {
        const list = await (await request.get('/api/v1/instituciones', { params: { limit: 1 } })).json()
        const path = `/api/v1/instituciones/id/${list.data[0].id}/transacciones`
        const body = await expectProblem(await request.get(path), 422, 'validation_error', path)
        expect(body.errors.map((e: { parameter: string }) => e.parameter)).toContain('anio')
    })

    test('400: cursor alterado', async ({ request }) => {
        const path = '/api/v1/instituciones'
        const body = await expectProblem(
            await request.get(path, { params: { cursor: 'cursor-invalido-qa' } }),
            400,
            'bad_request',
            path
        )
        expect(body.errors[0].parameter).toBe('cursor')
    })

    test('405: HEAD no permitido, con Allow: GET', async ({ request }) => {
        const res = await request.head('/api/v1/instituciones')
        expect(res.status()).toBe(405)
        expect(res.headers()['allow']).toBe('GET')
    })
})

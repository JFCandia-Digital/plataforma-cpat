import { test, expect } from '@playwright/test'

const NIVELES = ['municipalidad', 'nivel_central']
const VIGENCIAS = ['vigente', 'no_vigente']

function expectInstitucion(i: Record<string, unknown>) {
    expect(typeof i.id).toBe('number')
    expect(i.codigo).toEqual(expect.any(String))
    expect(i.nombre).toEqual(expect.any(String))
    expect(NIVELES).toContain(i.nivel)
    expect(VIGENCIAS).toContain(i.vigencia)
    for (const k of ['sigla', 'codigo_ministerio', 'ministerio']) {
        expect(i[k] === null || typeof i[k] === 'string', `${k} debe ser string|null`).toBe(true)
    }
}

test.describe('GET /api/v1/instituciones', () => {
    test('colección con cursor: envoltorio data/meta/links y headers de caché y seguridad', async ({ request }) => {
        const res = await request.get('/api/v1/instituciones', { params: { limit: 3 } })
        expect(res.status()).toBe(200)
        const h = res.headers()
        expect(h['content-type']).toContain('application/json')
        expect(h['etag']).toBeTruthy()
        expect(h['cache-control']).toContain('public')
        expect(h['x-request-id']).toMatch(/^[0-9a-f]{32}$/)
        expect(h['strict-transport-security']).toContain('max-age=')
        expect(h['x-content-type-options']).toBe('nosniff')
        expect(h['ratelimit-limit']).toBeTruthy()

        const body = await res.json()
        expect(body.data).toHaveLength(3)
        body.data.forEach(expectInstitucion)
        expect(body.meta).toMatchObject({ limit: 3, count: 3 })
        expect(body.meta.total).toBeGreaterThanOrEqual(3)
        expect(body.links.self).toBe('/api/v1/instituciones?limit=3')
        expect(body.meta.next_cursor).toEqual(expect.any(String))
        expect(body.links.next).toContain(`cursor=${body.meta.next_cursor}`)
    })

    test('paginación: la segunda página no repite filas y trae total null', async ({ request }) => {
        const p1 = await (await request.get('/api/v1/instituciones', { params: { limit: 2 } })).json()
        const res = await request.get(p1.links.next)
        expect(res.status()).toBe(200)
        const p2 = await res.json()
        expect(p2.meta.total).toBeNull()
        const ids1 = p1.data.map((i: { id: number }) => i.id)
        for (const i of p2.data) expect(ids1).not.toContain(i.id)
    })

    test('ETag: If-None-Match devuelve 304', async ({ request }) => {
        const first = await request.get('/api/v1/instituciones', { params: { limit: 1 } })
        const etag = first.headers()['etag']
        const res = await request.get('/api/v1/instituciones', {
            params: { limit: 1 },
            headers: { 'If-None-Match': etag },
        })
        expect(res.status()).toBe(304)
    })

    test('filtro sin coincidencias responde 200 con data vacía', async ({ request }) => {
        const res = await request.get('/api/v1/instituciones', {
            params: { codigo: 'QA-NO-EXISTE-00000', limit: 5 },
        })
        expect(res.status()).toBe(200)
        const body = await res.json()
        expect(body.data).toEqual([])
    })

    test('detalle por id: {data: {...}} coherente con la colección', async ({ request }) => {
        const list = await (await request.get('/api/v1/instituciones', { params: { limit: 1 } })).json()
        const ref = list.data[0]
        const res = await request.get(`/api/v1/instituciones/${ref.id}`)
        expect(res.status()).toBe(200)
        const body = await res.json()
        expectInstitucion(body.data)
        expect(body.data).toEqual(ref)
    })
})

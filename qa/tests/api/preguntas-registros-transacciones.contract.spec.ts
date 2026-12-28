import { test, expect } from '@playwright/test'

let institucionId: number

test.beforeAll(async ({ request }) => {
    const body = await (await request.get('/api/v1/instituciones', { params: { limit: 1 } })).json()
    institucionId = body.data[0].id
})

test('GET /preguntas-respuestas: colección sin paginación con alternativas', async ({ request }) => {
    const res = await request.get('/api/v1/preguntas-respuestas')
    expect(res.status()).toBe(200)
    const body = await res.json()
    expect(body).not.toHaveProperty('links')
    expect(body.meta.total).toBe(body.data.length)
    expect(body.data.length).toBeGreaterThan(0)
    for (const p of body.data) {
        expect(typeof p.id_pregunta).toBe('number')
        expect(p.pregunta).toEqual(expect.any(String))
        expect(Array.isArray(p.alternativas)).toBe(true)
        for (const a of p.alternativas) {
            expect(a.id_pregunta).toBe(p.id_pregunta)
            expect(typeof a.id_alternativa).toBe('number')
        }
    }
})

test('GET /instituciones/id/{id}/registros y /registros/{id}: estructura y coherencia', async ({ request }) => {
    const res = await request.get(`/api/v1/instituciones/id/${institucionId}/registros`, { params: { limit: 1 } })
    expect(res.status()).toBe(200)
    const list = await res.json()
    expect(list.meta).toMatchObject({ limit: 1 })
    test.skip(list.data.length === 0, 'La institución de referencia no tiene registros en este ambiente')

    const r = list.data[0]
    expect(typeof r.id).toBe('number')
    expect(r.codigo).toEqual(expect.any(String))
    expect(r.tipo_procedimiento).toMatchObject({ id: expect.any(String), descripcion: expect.any(String) })
    expect(r.institucion.id).toBe(institucionId)

    const detail = await request.get(`/api/v1/registros/${r.id}`)
    expect(detail.status()).toBe(200)
    const d = await detail.json()
    expect(d.data.id).toBe(r.id)
    expect(d.data.codigo).toBe(r.codigo)
})

test('GET /instituciones/id/{id}/transacciones: 12 meses por canal', async ({ request }) => {
    const anio = new Date().getFullYear() - 1
    const res = await request.get(`/api/v1/instituciones/id/${institucionId}/transacciones`, {
        params: { anio, limit: 2 },
    })
    test.skip(res.status() === 400, `Sin datos de transacciones para ${anio} en este ambiente`)
    expect(res.status()).toBe(200)
    const body = await res.json()
    expect(body.meta.anio).toBe(anio)
    for (const t of body.data) {
        expect(t.institucion.id).toBe(institucionId)
        expect(['digital', 'presencial', 'telefonico']).toContain(t.canal)
        expect(['vigente', 'no_vigente']).toContain(t.vigencia_canal)
        expect(t.meses).toHaveLength(12)
        for (const m of t.meses) {
            expect(m.cantidad === null || typeof m.cantidad === 'number').toBe(true)
        }
    }
})

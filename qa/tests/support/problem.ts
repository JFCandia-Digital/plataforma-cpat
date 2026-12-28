import { expect, type APIResponse } from '@playwright/test'

/** Contrato de errores RFC 9457 (public-api/docs/convenciones.md#errores-rfc-9457). */
export async function expectProblem(res: APIResponse, status: number, code: string, path: string) {
    expect(res.status()).toBe(status)
    expect(res.headers()['content-type']).toContain('application/problem+json')
    const body = await res.json()
    expect(body).toMatchObject({
        type: `urn:cpat:public-api:problem:${code.replace(/_/g, '-')}`,
        status,
        code,
        instance: path,
    })
    expect(typeof body.title).toBe('string')
    expect(typeof body.detail).toBe('string')
    expect(body.request_id).toMatch(/^[0-9a-f]{32}$/)
    if (status === 400 || status === 422) {
        expect(Array.isArray(body.errors)).toBe(true)
        for (const e of body.errors) {
            expect(typeof e.parameter).toBe('string')
            expect(typeof e.message).toBe('string')
        }
    } else {
        expect(body.errors).toBeNull()
    }
    // Nunca deben filtrarse trazas ni SQL.
    expect(JSON.stringify(body)).not.toMatch(/Traceback|SELECT\s|psycopg|sqlalchemy/i)
    return body
}

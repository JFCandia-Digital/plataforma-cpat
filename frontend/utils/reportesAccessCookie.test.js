import assert from 'node:assert/strict'
import { test } from 'node:test'
import { reportesAccessCookie } from './reportesAccessCookie.js'

test('guarda el token solo para /reportes', () => {
    assert.equal(
        reportesAccessCookie('abc.def', true),
        'cpat_access=abc.def; Path=/reportes; SameSite=Lax; Secure'
    )
})

test('sin token borra la cookie', () => {
    assert.equal(reportesAccessCookie('', false), 'cpat_access=; Path=/reportes; SameSite=Lax; Max-Age=0')
})

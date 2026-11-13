import assert from 'node:assert/strict'
import { test } from 'node:test'
import { isPeriodDisabled } from './periodStatus.js'

test('período deshabilitado cuando habilitado es false', () => {
    assert.equal(isPeriodDisabled({ habilitado: false }), true)
})

test('período habilitado cuando habilitado es true', () => {
    assert.equal(isPeriodDisabled({ habilitado: true }), false)
})

test('sin datos del período no se marca como deshabilitado', () => {
    assert.equal(isPeriodDisabled(undefined), false)
    assert.equal(isPeriodDisabled({}), false)
    assert.equal(isPeriodDisabled({ habilitado: null }), false)
})

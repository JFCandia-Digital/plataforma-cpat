import assert from 'node:assert/strict'
import { test } from 'node:test'
import { apiErrorMessages } from './apiErrorMessages.js'

test('lee fechas[] de un 403 de periodos', () => {
    const msgs = apiErrorMessages({
        response: {
            status: 403,
            data: { fechas: ['Las fechas se solapan con otros periodos.'] },
        },
    })
    assert.equal(msgs.length, 1)
    assert.match(msgs[0], /solapan/)
})

test('aplana message string de PUT 400', () => {
    const msgs = apiErrorMessages({
        response: {
            status: 400,
            data: {
                message: 'La fecha de inicio no puede ser menor a la fecha actual.',
            },
        },
    })
    assert.equal(msgs[0], 'La fecha de inicio no puede ser menor a la fecha actual.')
})

test('fallback con status si el cuerpo está vacío', () => {
    const msgs = apiErrorMessages({ response: { status: 403, data: {} } }, 'No se pudo guardar')
    assert.equal(msgs[0], 'No se pudo guardar (403)')
})

import assert from 'node:assert/strict'
import { test } from 'node:test'
import { currentPathHeader } from './currentPathHeader.js'

test('arma pathname + search + hash', () => {
    assert.equal(
        currentPathHeader({
            pathname: '/management/periods',
            search: '?x=1',
            hash: '#y',
        }),
        '/management/periods?x=1#y'
    )
})

test('vacío si no hay location', () => {
    assert.equal(currentPathHeader(null), '')
})

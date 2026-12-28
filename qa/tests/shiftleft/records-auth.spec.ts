import { readFileSync } from 'node:fs'
import { test, expect, expectNoSeriousA11yViolations } from '../e2e/fixtures'
import { IS_LOCAL } from '../support/env'
import { LOCAL_SESSION_PATH } from '../support/auth-local'

test.describe('Shift-left local autenticado', () => {
    test.skip(!IS_LOCAL, 'Solo ambiente local')

    test.beforeEach(async ({ page }) => {
        const session = JSON.parse(readFileSync(LOCAL_SESSION_PATH, 'utf8')) as unknown
        await page.addInitScript((value) => {
            window.sessionStorage.setItem('session', JSON.stringify(value))
        }, session)
    })

    test('/records con sesión local muestra la nómina y cumple WCAG AA', async ({ page }) => {
        await page.goto('/records')
        await expect(page).not.toHaveURL(/\/auth\/access-denied$/)
        await expect(page.getByText('¿Cuáles son los tipos de registros?')).toBeVisible({ timeout: 15_000 })
        await expectNoSeriousA11yViolations(page, 'records-auth-local')
    })
})

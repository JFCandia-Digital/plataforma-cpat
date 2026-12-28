import { test, expect, expectNoSeriousA11yViolations } from './fixtures'

test.describe('Accesibilidad WCAG 2.1 AA (vistas públicas)', () => {
    test('acceso denegado', async ({ page }) => {
        await page.goto('/auth/access-denied')
        await expect(page.getByRole('button', { name: 'Ir al home' })).toBeVisible()
        await expectNoSeriousA11yViolations(page, 'access-denied')
    })

    test('error de login (no registrado)', async ({ page }) => {
        await page.goto('/auth/error')
        await expect(page.getByRole('button', { name: 'Ir al home' })).toBeVisible()
        await expectNoSeriousA11yViolations(page, 'auth-error')
    })

    test('error de login (state expirado)', async ({ page }) => {
        await page.goto('/auth/error?motivo=state_expirado')
        await expect(page.getByText('Tu inicio de sesión expiró')).toBeVisible()
        await expectNoSeriousA11yViolations(page, 'auth-error-state-expirado')
    })

    test('pantalla de carga inicial', async ({ page }) => {
        await page.goto('/auth/forward')
        await page.waitForLoadState('networkidle')
        await expectNoSeriousA11yViolations(page, 'auth-forward')
    })
})

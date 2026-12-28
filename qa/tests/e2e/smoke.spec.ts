import { test, expect } from './fixtures'

test.describe('Smoke E2E (anónimo)', () => {
    test('home anónima redirige al login (/oauth) sin llegar a ClaveÚnica', async ({ page, blocked }) => {
        await page.goto('/')
        await expect(page).toHaveTitle(/Catálogo de Procedimientos administrativos y tramitaciones/)
        await expect(page.locator('html')).toHaveAttribute('lang', 'es-CL')
        await expect(page).toHaveURL(/\/auth\/forward$/, { timeout: 10_000 })
        await expect.poll(() => blocked).toContain('GET /oauth')
    })

    for (const path of ['/home', '/records', '/transactions', '/management/institutions']) {
        test(`ruta protegida ${path} sin sesión termina en acceso denegado`, async ({ page }) => {
            await page.goto(path)
            await expect(page).toHaveURL(/\/auth\/access-denied$/, { timeout: 10_000 })
            await expect(page.getByText('Al parecer no tienes acceso para ver esta pagina')).toBeVisible()
        })
    }

    test('acceso denegado: mensaje, contacto de mesa de ayuda y botón al home', async ({ page, blocked }) => {
        await page.goto('/auth/access-denied')
        await expect(page.getByText('Al parecer no tienes acceso para ver esta pagina')).toBeVisible()
        await expect(page.getByText('tramites@digital.gob.cl')).toBeVisible()
        await expect(page.getByRole('button', { name: 'Ir al home' })).toBeVisible()
        // Al montar, limpia la sesión y redirige al logout de ClaveÚnica (bloqueado por la fixture).
        await expect.poll(() => blocked).toContain('GET /auth/logout-claveunica')
    })

    test('error de login: usuario no registrado', async ({ page }) => {
        await page.goto('/auth/error')
        await expect(page.getByText('Al parecer no estás registrado en la plataforma CPAT')).toBeVisible()
        await expect(page.getByRole('button', { name: 'Ir al home' })).toBeVisible()
    })

    test('error de login: state expirado reintenta el login a los 5 s', async ({ page, blocked }) => {
        await page.goto('/auth/error?motivo=state_expirado')
        await expect(page.getByText('Tu inicio de sesión expiró')).toBeVisible()
        await expect.poll(() => blocked, { timeout: 9_000 }).toContain('GET /oauth')
    })
})

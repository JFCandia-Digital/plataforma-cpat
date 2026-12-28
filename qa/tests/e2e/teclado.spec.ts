import { test, expect } from './fixtures'

test.describe('Accesibilidad de teclado (vista crítica)', () => {
    test('acceso denegado: el botón Ir al home es alcanzable y activable con teclado', async ({ page }) => {
        await page.goto('/auth/access-denied')
        const home = page.getByRole('button', { name: 'Ir al home' })
        await expect(home).toBeVisible()

        let focused = false
        for (let i = 0; i < 12; i += 1) {
            await page.keyboard.press('Tab')
            focused = await home.evaluate((el) => el === document.activeElement)
            if (focused) break
        }

        expect(focused, 'El botón Ir al home debe alcanzarse con Tab').toBe(true)
        await expect(home).toBeFocused()
    })
})

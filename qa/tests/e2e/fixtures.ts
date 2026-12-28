import { test as base, expect, type Page } from '@playwright/test'
import AxeBuilder from '@axe-core/playwright'
import { FRONTEND_URL } from '../support/env'

/**
 * Navegación anónima y de solo lectura:
 *  - Se bloquea todo método distinto de GET (no se escribe nada en el ambiente).
 *  - Se bloquean /oauth y /auth/logout-claveunica y cualquier navegación fuera del front: nunca se llega a
 *    ClaveÚnica. Se responde 204 para que Chrome mantenga el documento actual y se pueda auditar la vista.
 */
type Fixtures = { blocked: string[] }

const AUTH_REDIRECT = /^\/(oauth|auth\/logout-claveunica)(\/|$)/

export const test = base.extend<Fixtures>({
    // auto: el bloqueo corre en todo E2E, aunque el test no pida `blocked`.
    blocked: [
        async ({ context }, use) => {
            const blocked: string[] = []
            const origin = new URL(FRONTEND_URL).origin
            await context.route('**/*', (route) => {
                const req = route.request()
                const url = new URL(req.url())
                const external = req.isNavigationRequest() && url.origin !== origin
                if (req.method() !== 'GET' || AUTH_REDIRECT.test(url.pathname) || external) {
                    blocked.push(`${req.method()} ${url.origin === origin ? url.pathname : url.href}`)
                    return route.fulfill({ status: 204 })
                }
                return route.continue()
            })
            await use(blocked)
        },
        { auto: true },
    ],
})

export { expect }

const WCAG_AA = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']

/** WCAG AA con axe: falla con violaciones critical/serious y adjunta el detalle completo al reporte. */
export async function expectNoSeriousA11yViolations(page: Page, name: string) {
    const results = await new AxeBuilder({ page })
        .withTags(WCAG_AA)
        // `npm run dev` inyecta Nuxt DevTools; staging/cert no lo tienen y no forma parte de la vista CPAT.
        .exclude('nuxt-devtools-frame')
        .exclude('#nuxt-devtools-container')
        .analyze()
    await test.info().attach(`axe-${name}.json`, {
        body: JSON.stringify(results.violations, null, 2),
        contentType: 'application/json',
    })
    const serious = results.violations
        .filter((v) => v.impact === 'critical' || v.impact === 'serious')
        .map((v) => ({
            id: v.id,
            impact: v.impact,
            help: v.help,
            nodes: v.nodes.map((n) => n.target.join(' ')).slice(0, 5),
        }))
    expect(serious, `Violaciones WCAG AA critical/serious en ${name}`).toEqual([])
}

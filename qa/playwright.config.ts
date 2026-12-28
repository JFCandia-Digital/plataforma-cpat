import { defineConfig, devices } from '@playwright/test'
import { FRONTEND_URL, PUBLIC_API_URL } from './tests/support/env'

/**
 * Suite QA de solo lectura (Guía SGD). Solo GET/HEAD contra la API y navegación anónima en el front.
 * workers=1: la API pública aplica rate limit (60 req/min por cliente).
 * retries=1: permite detectar flaky tests; un test que pasa solo en reintento se reporta como defecto.
 */
export default defineConfig({
    testDir: './tests',
    fullyParallel: false,
    workers: 1,
    retries: 1,
    forbidOnly: !!process.env.CI,
    timeout: 30_000,
    expect: { timeout: 10_000 },
    reporter: [
        ['list'],
        ['html', { outputFolder: 'playwright-report', open: 'never' }],
        ['json', { outputFile: 'playwright-report/results.json' }],
    ],
    use: {
        trace: 'retain-on-failure',
        screenshot: 'only-on-failure',
        video: 'off',
        locale: 'es-CL',
    },
    projects: [
        {
            name: 'api',
            testDir: './tests/api',
            use: { baseURL: PUBLIC_API_URL, extraHTTPHeaders: { 'User-Agent': 'cpat-qa-playwright' } },
        },
        {
            name: 'e2e',
            testDir: './tests/e2e',
            use: { ...devices['Desktop Chrome'], baseURL: FRONTEND_URL },
        },
    ],
})

import { defineConfig, devices } from '@playwright/test'
import { FRONTEND_URL, IS_LOCAL, PUBLIC_API_URL } from './tests/support/env'

/**
 * Suite QA (Guía SGD).
 * - staging: solo GET/HEAD y navegación anónima.
 * - local: misma base anónima + auth de prueba vía POST /auth/local.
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
    projects: IS_LOCAL
        ? [
              {
                  name: 'api',
                  testDir: './tests/api',
                  testIgnore: [
                      '**/errores.contract.spec.ts',
                      '**/instituciones.contract.spec.ts',
                      '**/preguntas-registros-transacciones.contract.spec.ts',
                  ],
                  use: { baseURL: PUBLIC_API_URL, extraHTTPHeaders: { 'User-Agent': 'cpat-qa-playwright' } },
              },
              {
                  name: 'e2e',
                  testDir: './tests/e2e',
                  use: { ...devices['Desktop Chrome'], baseURL: FRONTEND_URL },
              },
              {
                  name: 'setup-local',
                  testDir: './tests/shiftleft',
                  testMatch: /auth\.setup\.ts/,
              },
              {
                  name: 'e2e-auth',
                  testDir: './tests/shiftleft',
                  testMatch: /.*\.spec\.ts/,
                  dependencies: ['setup-local'],
                  use: { ...devices['Desktop Chrome'], baseURL: FRONTEND_URL },
              },
          ]
        : [
              {
                  name: 'api',
                  testDir: './tests/api',
                  testIgnore: ['**/local-auth.contract.spec.ts'],
                  use: { baseURL: PUBLIC_API_URL, extraHTTPHeaders: { 'User-Agent': 'cpat-qa-playwright' } },
              },
              {
                  name: 'e2e',
                  testDir: './tests/e2e',
                  use: { ...devices['Desktop Chrome'], baseURL: FRONTEND_URL },
              },
          ],
})

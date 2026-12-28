import { test as setup } from '@playwright/test'
import { IS_LOCAL } from '../support/env'
import { loginLocal, saveLocalSession } from '../support/auth-local'

setup('autenticar usuario local de prueba', async ({ request }) => {
    setup.skip(!IS_LOCAL, 'La autenticación local solo corre con qa.config.local.json')
    const session = await loginLocal(request)
    saveLocalSession(session)
})

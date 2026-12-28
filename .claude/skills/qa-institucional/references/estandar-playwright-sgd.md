# Estándar de Pruebas Playwright — SGD

Guía de referencia para mantener consistencia en los tests Playwright + TypeScript de los productos de la institución.

## 1. Tipos de pruebas

1. **API / Contratos (`tests/api/`)**
   - Usar `APIRequestContext` (`request`).
   - Validar status, headers relevantes, estructura y errores `4xx`.
   - Preferir contratos estables: RFC 9457, OpenAPI, salud.
2. **Smoke E2E (`tests/e2e/`)**
   - Cubrir recorridos críticos: entrada, denegación, error y salida.
   - Selectores: `getByRole`, `getByLabel`, `getByTestId`. Evitar CSS frágil.
3. **Accesibilidad WCAG 2.1 AA**
   - `@axe-core/playwright` con tags `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`.
   - `critical` y `serious` fallan la prueba.
4. **Teclado**
   - En al menos una vista crítica, el control principal debe alcanzarse y activarse con teclado.
5. **Shift-left local**
   - Auth de prueba solo en local.
   - Sesión en `.auth/` ignorada por git.
   - Staging no reutiliza esa auth.

## 2. Autenticación

- Login propio: setup project por rol, sesión en `.auth/<rol>.json`.
- ClaveÚnica: solo usuarios de prueba o mock local.
- CAPTCHA o anti-bot: detener y reportar. No evadir.
- En ambientes compartidos no hay login de escritura.

## 3. Estabilidad

- `workers` acotados si hay rate limit.
- `retries=1` solo para **detectar** flaky, no para maquillarlo.
- Un flaky bloquea igual que un FAIL.
- Timeouts explícitos; no uses sleeps fijos salvo un contrato temporal del producto.
- Typecheck obligatorio: `tsc --noEmit`.

## 4. Datos y seguridad

- Cero datos de producción.
- Cero secretos en specs, fixtures, reportes o prompts.
- Allowlist de hosts no productivos.
- En staging/cert: GET/HEAD y bloqueo de IdP externo.

## 5. Calidad del test

- Un test, una intención.
- El nombre describe el comportamiento observable.
- Si el producto cambia, se actualiza el test; no se borra la aserción.
- No duplicar specs: revisar el catálogo del repo antes de crear cobertura.

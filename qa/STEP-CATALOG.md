# STEP-CATALOG — `plataforma-cpat`

Índice base para reutilizar piezas existentes en validaciones locales (Shift-Left).

## Servicios y Healthchecks locales
- Backend (Flask + RQ): `http://localhost:8000/health`
- API Pública (FastAPI): `http://localhost:8001/health`
- Frontend (Nuxt 4 / Vue 3): `http://localhost:3000/`

## Base existente (`qa/tests/`) — NO duplicar sin revisar
- `qa/tests/support/env.ts` — Variables y resolución de entorno.
- `qa/tests/support/problem.ts` — Manejo de errores / respuestas problem+json.
- `qa/tests/e2e/fixtures.ts` — Fixtures de Playwright.
- `qa/tests/api/salud.spec.ts` — Checks de salud de API.
- `qa/tests/e2e/accesibilidad.spec.ts` — Checks de accesibilidad.
- `qa/tests/e2e/smoke.spec.ts` — Humo existente.

## Auth y flujos de referencia del repo
- Backend auth local: `backend/auth_local.py` (`POST /auth/local` solo con `ENVIRONMENT=local`).
- Frontend auth/sesión: `frontend/stores/auth.store.js`, `frontend/services/auth/auth.service.js`, `frontend/utils/sessionAuthHeaders.js`.

## Zona aislada para pruebas locales
- `qa/tests/local/` (ignorada en Git; etiquetas `@LOCAL_WIP`).
- Promoción a la suite oficial: siempre mediante PR y revisión.
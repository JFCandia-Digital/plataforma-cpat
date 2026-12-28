# Operación QA — comandos y preflight

Referencia operativa del skill `qa-institucional`. El skill no levanta servicios.

## Selección de ambiente

| Objetivo | Config | Healthcheck | Suite |
| :--- | :--- | :--- | :--- |
| Shift-left local | `qa.config.local.json` | `.../healthcheck.ts qa.config.local.json` | `npm --prefix qa run test:local` |
| Staging / PR | `qa.config.json` | `.../healthcheck.ts` | `npm --prefix qa test` |

`qa.config.json` no se usa para validar un cambio que solo existe en la máquina del desarrollador.

## Preflight

```bash
npx --yes tsx .claude/skills/qa-institucional/scripts/preflight.ts
npx --yes tsx .claude/skills/qa-institucional/scripts/preflight.ts qa.config.local.json
```

Falla si:

- no existe el config
- `environment` es producción
- un `baseUrl` no es local/staging/cert/dev
- falta `qa/package.json` o `qa/node_modules`
- falta una variable de `requiredEnvVars`
- el ambiente es `local` y `QA_TEST_RUT` no está definido

Nunca imprimas el valor de `QA_TEST_RUT`.

## Healthcheck

```bash
npx --yes tsx .claude/skills/qa-institucional/scripts/healthcheck.ts
npx --yes tsx .claude/skills/qa-institucional/scripts/healthcheck.ts qa.config.local.json
```

Timeout por servicio: 10 s. Si falla, no hay Playwright.

## Local: requisitos previos

Deben responder:

- frontend `http://localhost:3000/`
- backend `http://localhost:8000/health`
- public-api `http://localhost:8001/health`

Auth de prueba:

- `POST /auth/local` solo con `ENVIRONMENT=local|dev|devel`
- `QA_TEST_RUT` = cuerpo de 8 dígitos, sin DV
- usuario local activo; nunca producción

En Windows, si `just` no encuentra `sh`:

```bash
cd frontend && npm run dev
```

## Staging: solo lectura

- Host típico: el declarado en `qa.config.json`
- Métodos: GET/HEAD
- Bloquear `/oauth`, logout ClaveÚnica y navegación externa
- No usar `QA_TEST_RUT`
- No correr `test:local`

## Reportes

```bash
npm --prefix qa run report:dev
npm --prefix qa run report:html
```

Artefactos:

- `qa/playwright-report/results.json`
- `qa/playwright-report/index.html`
- `qa/playwright-report/dashboard-dev.html`

Si `results.json` no existe, la suite no se corrió o el reporter falló. No inventes un PASS.

## Lectura sin reejecutar

Si el usuario pide analizar el último reporte:

1. Confirma el ambiente por `config.projects` / `baseURL` de `results.json`
2. Lee stats: expected, unexpected, flaky, skipped
3. No vuelvas a correr Playwright
4. Aclara que ese dictamen corresponde a esa corrida, no a otra

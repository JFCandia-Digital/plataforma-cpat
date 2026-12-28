# Resumen QA — Plataforma CPAT

**Estado:** {{ESTADO}} · **Ambiente:** {{AMBIENTE}} · **Compuerta:** {{COMPUERTA}}  
**Tests:** {{PASSED}}/{{TOTAL}} · **FAIL:** {{FAILED}} · **Flaky:** {{FLAKY}} · **Skipped:** {{SKIPPED}} · **Tiempo:** {{DURACION}}

## Healthcheck y typecheck
- Healthcheck: {{HEALTHCHECK}}
- Typecheck: {{TYPECHECK}}
- Config: `{{CONFIG}}`

## Acción requerida
> Si todo pasó con 0 flaky, omitir esta sección.

| Tipo | Clase | Archivo / Endpoint | Qué ocurrió (esperado vs real) | Reproducir |
| :--- | :--- | :--- | :--- | :--- |
| `{{TIPO}}` | `{{CLASE}}` | `{{RUTA_O_ENDPOINT}}` | {{DETALLE_CORTO}} | `cd qa && npx playwright test {{SPEC_FILE}}` |

Clases válidas: `producto`, `ambiente`, `despliegue`, `flaky`, `ejecucion`.

## Cobertura de la corrida
- API / contratos: {{API}}
- E2E / smoke: {{E2E}}
- WCAG AA: {{A11Y}}
- Teclado / shift-left: {{EXTRA}}

## Dictamen
{{DICTAMEN}}

Local verde no cierra merge. Staging verde y 0 flaky sí habilita PR.

## Evidencia
- Dashboard: `qa/playwright-report/dashboard-dev.html`
- Playwright: `qa/playwright-report/index.html`
- JSON: `qa/playwright-report/results.json`
- Fallos: `qa/test-results/`

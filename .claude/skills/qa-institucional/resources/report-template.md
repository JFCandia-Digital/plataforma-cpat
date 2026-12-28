# Resumen QA — Plataforma CPAT

**Estado:** {{ESTADO}} · **Tests:** {{PASSED}}/{{TOTAL}} · **Flaky:** {{FLAKY}} · **Tiempo:** {{DURACION}} · **Ambiente:** {{AMBIENTE}}

## Acción Requerida (Solo si hubo fallos o alertas WCAG AA)
> *Si todo pasó con 0 flaky, omitir esta sección.*

| Tipo | Archivo / Endpoint afectado | Qué ocurrió (Esperado vs. Real) | Comando para reproducir |
| :--- | :--- | :--- | :--- |
| `{{TIPO}}` | `{{RUTA_O_ENDPOINT}}` | {{DETALLE_CORTO}} | `cd qa && npx playwright test {{SPEC_FILE}}` |

## Evidencia Técnica
- **Reporte visual y trazas:** `qa/playwright-report/index.html`
- **Resultado JSON:** `qa/playwright-report/results.json`

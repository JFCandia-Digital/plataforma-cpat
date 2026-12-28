## Summary
-

## Checklist SGD / QA
- [ ] El cambio tiene propósito claro y alcance acotado
- [ ] Healthcheck QA ejecutado (`qa.config.local.json` en local o `qa.config.json` en staging)
- [ ] `npm --prefix qa run typecheck` y suite Playwright en verde, 0 flaky
- [ ] Contratos, smoke E2E y WCAG AA cubren el riesgo del cambio
- [ ] Sin secretos, `.env` ni datos de producción
- [ ] Accesibilidad y privacidad consideradas
- [ ] `AGENTS.md` / docs actualizados si cambió el flujo

## Test plan
- [ ] Local shift-left (`npm --prefix qa run test:local`) si el cambio es de producto
- [ ] Staging solo lectura (`npm --prefix qa test`) antes de pedir merge

# Guía para Personas y Agentes — Plataforma CPAT

Monorepo oficial de la Plataforma CPAT (Secretaría de Gobierno Digital).

## Arquitectura del Monorepo
- \ackend/\: API principal en Python (Flask) y workers RQ.
- \public-api/\: API pública de solo lectura en FastAPI (\/api/v1\).
- \rontend/\: Interfaz web en Nuxt / Vue.
- \qa/\: Suite automatizada de QA en Playwright + TypeScript (aislada del \package.json\ raíz).

## Comandos Principales
- Levantar entorno local: \just dev\ (o \just up-postgres && just migrate && just front-dev\). En Windows, si `just` no encuentra `sh`, levantar el front con `cd frontend && npm run dev`.
- Chequeo general del repo: \just check\.
- Preflight staging: \
px --yes tsx .claude/skills/qa-institucional/scripts/preflight.ts\.
- Preflight local: \
px --yes tsx .claude/skills/qa-institucional/scripts/preflight.ts qa.config.local.json\.
- Healthcheck staging: \
px --yes tsx .claude/skills/qa-institucional/scripts/healthcheck.ts\.
- Healthcheck local (shift-left): \
px --yes tsx .claude/skills/qa-institucional/scripts/healthcheck.ts qa.config.local.json\.
- Suite QA staging (compuerta PR): \cd qa && npm run typecheck && npm test\.
- Suite QA local (shift-left): definir \QA_TEST_RUT\ en el entorno, sin pegarlo en reportes, y correr \cd qa && npm run typecheck && npm run test:local\.
- Local verde no cierra merge. Staging verde y 0 flaky sí habilita PR.

## Reglas para Agentes y Desarrollo Seguro (Guía SGD)
- **Servicios de IA aprobados:** Utilizar exclusivamente Amazon Bedrock (\us-west-2\) con credenciales temporales AWS SSO.
- **Cero secretos ni datos reales:** Prohibido leer o exponer \.env\, tokens, credenciales o datos de producción.
- **Solo lectura en ambientes compartidos:** Las pruebas contra \staging\ o \cert\ solo ejecutan métodos \GET\/\HEAD\ y bloquean tráfico externo hacia ClaveÚnica.
- **Calidad incorporada:** Todo cambio funcional debe incluir pruebas de contrato, E2E o regresión (\qa-institucional\). Los *flaky tests* se tratan como defectos.
# Copilot · cpat-ms-backend-api

Leé `AGENTS.md` y `InteropWorkspace/.ai/harness/agent-onboarding.md`.
Oficio: `sgd-dev-handbook.instructions.md`. Dominio: `cpat-domain.instructions.md`.

Monolito cert. Sin Envoy. Redis ns `cpat`. S3 `bucket-cpat-cert` + stream `/contenidos/archivo/<id>`.
Listados de tablas: cache Redis `list:<recurso>:…` (no `/estado-periodo`).
No pytest/TRUNCATE contra la RDS de trabajo. Smoke: `/_smoke`.

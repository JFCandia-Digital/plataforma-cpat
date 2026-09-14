# cpat-ms-backend-api — Agent Instructions

Monolito Flask (auth + negocio) para **cert**. Rama `cert`. Helm `values-cpat-api-cert.yaml`. Namespace `cpat-cert`.

## Carga el arnés
1. Workspace `infra-ctw-interop.code-workspace`
2. Hub: `InteropWorkspace/.ai/harness/agent-onboarding.md`
3. Oficio: `InteropWorkspace/.ai/skills/sgd-dev-handbook.instructions.md`
4. Dominio: `cpat-domain.instructions.md`
5. IaC padre: `../AGENTS.md` · README local: `README.md`

**Cert no usa Envoy.** Redis: `redis.cpat.svc.cluster.local` (ns `cpat`, no destruir). Bucket: `S3_BUCKET_NAME=bucket-cpat-cert`.

## Comandos
```bash
# local (ver README; no pytest contra la RDS de trabajo)
docker compose up
```
Smoke in-cluster: `/_smoke` · cómo leerlo: `docs/smoke.md` · catálogo `/_smoke/catalog.json`.

## Invariantes
- Presign S3 con región `us-west-2` + virtual-host (`s3_actions.s3_client`)
- Listado de documentos: `url_preview=/contenidos/archivo/<id>` + stream `GET /contenidos/archivo/<id>`
- Dump `s3://contenidos.cpat.gob.cl/...` se reescribe al bucket de env (`cert_s3_parts`)
- Tablas admin en Redis: `list:{instituciones,usuarios,perfiles,grupos,periodos}:…` · no cachear `/estado-periodo`
- JWT 15 min. Refresh SPA: `POST /auth/refresh` `{token}` (no el blueprint `/refresh` de refresh-token)
- No TRUNCATE/pytest sobre datos vivos (`live-data-safety`)

## CODEOWNERS
`.github/CODEOWNERS` — plantilla comentada; descomentar equipos reales.

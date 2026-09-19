# Changelog · rama `cert`

Solo lo que el equipo de devel ya no tiene, o un delta de cert justificado.
El mapa vivo es [docs/devel-es-la-ley.md](docs/devel-es-la-ley.md).

## 2026-09-19

### Libs alineadas con devel

Devel (`cpat-ms-backend-api-devel/libs`) ya no trae estas carpetas. En cert
`backend/` no las importaba. Se eliminan:

- `libs/smorest-crud` (y la path-dep en `pyproject.toml`)
- `libs/flask-acl`
- `libs/base-models`
- `libs/roles_and_permissions`
- `libs/sqlalchemy-softdelete`

Siguen (igual que devel): `auditoria-service`, `check_permission`, `claveunica`,
`constantes`, `db-connector`, `jwt-connector`, `log-connector`, `logger`.

**Delta de empaque (no es lib de negocio):** `gunicorn`, `waitress`, `flask-talisman`
siguen en `pyproject.toml` porque cert es un solo proceso + Swagger con CSP.
Justificación: [devel-es-la-ley.md](docs/devel-es-la-ley.md) § Swagger y § 9.

Validar: `python3 -m unittest tests.test_libs_alignment`.

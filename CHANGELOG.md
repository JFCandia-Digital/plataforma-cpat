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

### Residual de logging por MS + `db-connector`

- Se elimina `backend/modules/transaccion/config/log_config.yaml` (devel no lo tiene; nadie lo leía). El log lo abre `log-connector`.
- `libs/db-connector` **no** se iguala al de devel: el pool y `Cache` en el conector son delta de un solo gunicorn. Código + § 10 de [devel-es-la-ley.md](docs/devel-es-la-ley.md).

Validar: `python3 -m unittest tests.test_libs_alignment`.

### Nueva estructura (sin simular los MS)

[docs/bienvenida.md](docs/bienvenida.md): el código de cada módulo está en
`backend/modules/`. Un host, puerto **8000**. No se publican 8001–8007 ni
alias `cpat-administracion`: hay que apuntar el front a este API.

### Arranque local a elección

`scripts/dev_up.py` (sin flags) abre un menú: todo Docker, API en el host,
tu Postgres, o solo el `.env`. `--stack` y `--workers` si no querés preguntar.
Postgres Docker en **5433**. La base Docker sale vacía.

### Mapa del sistema

[docs/mapa-del-sistema.md](docs/mapa-del-sistema.md): actores, casos de uso, secuencias
(login, JWT+pool, periodos, transacciones, documentos, reportes, Swagger, formulario PA,
carga masiva, RNT, auditoría) y flujos (Ingress, sesión SPA, estados de job/periodo).
No cambia comportamiento.

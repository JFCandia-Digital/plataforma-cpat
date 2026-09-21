# CPAT API

Un proceso Flask en el puerto **8000**: autenticación, administración, caracterización, contenidos, transacciones, reportes y auditoría. La rama de trabajo es `cert`.

Cómo levantarlo y dónde está el código: **[docs/guia-del-desarrollador.md](docs/guia-del-desarrollador.md)**.

```bash
aws sso login --profile ctw_cpat_cert
python3 scripts/dev_up.py --stack host-env-db
```

En Windows: `py -3 scripts/dev_up.py --stack host-env-db`. El `.env` no va a git: pégalo en `scripts/env.local`.

El front es el otro repositorio, misma rama. `API_*` = `http://127.0.0.1:8000`. Swagger: http://127.0.0.1:8000/docs.

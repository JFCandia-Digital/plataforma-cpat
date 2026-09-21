# CPAT API

Un proceso Flask en el puerto **8000**: autenticación, administración, caracterización, contenidos, transacciones, reportes y auditoría. La rama de trabajo es `cert`.

Cómo levantarlo y dónde está el código: **[docs/guia-del-desarrollador.md](docs/guia-del-desarrollador.md)**.

```bash
python3 scripts/dev_up.py --stack host-env-db
```

En Linux y en macOS (Intel o Apple Silicon) es ese comando. Si en macOS `python3` es el del sistema, usa `python3.13`. En Windows: `py -3 scripts\dev_up.py --stack host-env-db`. El `.env` no va a git: pégalo en `scripts/env.local`. La base son las variables `DB_*`. S3, si lo usas, son `AWS_ACCESS_KEY_ID` y `AWS_SECRET_ACCESS_KEY` en ese mismo archivo.

El front es el otro repositorio, misma rama. `API_*` = `http://127.0.0.1:8000`. Swagger: http://127.0.0.1:8000/docs.

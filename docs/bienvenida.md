# Bienvenida · un API, esta estructura

El negocio es el que ya conocés. La **arquitectura** es nueva y es la que hay que usar de ahora en adelante: un proceso Flask, un host, un `.env`, un Swagger.

No hay ocho contenedores ni ocho puertos. Si el front o un script todavía apuntan a `:8001` / `cpat-administracion`, hay que pasarlos a **este** API.

```
Dónde estaba el código              Dónde se trabaja ahora
projects/<modulo>/<modulo>/   →     backend/modules/<modulo>/
projects/<modulo>/app.py      →     no aplica (la factory es backend/app.py)
un .env por proyecto          →     un .env en la raíz
poetry en cada projects/      →     poetry una vez en la raíz
Swagger en cada MS            →     GET /docs en :8000
```

Los `routes/*.py` de cada módulo siguen ahí. El import cambió de paquete (`backend.modules.administracion…`).

---

## Cómo se habla con el API

| | |
|---|---|
| Host laptop | `http://127.0.0.1:8000` |
| Host cert | `https://cpat.cert.digital.gob.cl` |
| Login | `GET /oauth` (mismo contrato) |
| Swagger | `GET /docs` |
| Front | `API_BASE` y `API_OAUTH` (y el resto de `API_*` si existen) → **ese** host, puerto **8000** |

Workers: un contenedor por oficio, nombres nuevos (`cpat-worker-administracion`, …), misma imagen que el API, `WORKER_MODULE=…`.

---

## Cómo levantarlo

```bash
./scripts/dev-up.sh          # menú: Docker, host, tu Postgres, workers
./scripts/dev-up.sh --stack docker
```

Redis: `cpat-redis`. Postgres: el del menú (Docker o el tuyo). No se simula un MS por puerto.

Hoja de ruta: [guia-del-desarrollador.md](guia-del-desarrollador.md). Mapa: [mapa-del-sistema.md](mapa-del-sistema.md). Laptop: [local-env.md](local-env.md).

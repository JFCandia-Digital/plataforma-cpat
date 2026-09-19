# Bienvenida · el mismo CPAT, un solo API

Si venías de varios microservicios (`projects/autenticacion`, `administracion`, …), el negocio **no cambió**. Las rutas, los módulos y las libs son las de siempre. Lo que se unificó es el proceso: un Flask, un `.env`, un `poetry install`, un Swagger.

```
Antes                              Ahora
projects/autenticacion/…    →      backend/modules/autenticacion/…
projects/administracion/…   →      backend/modules/administracion/…
projects/caracterizacion/…  →      backend/modules/caracterizacion/…
projects/contenido/…        →      backend/modules/contenido/…
projects/transaccion/…      →      backend/modules/transaccion/…
projects/reporte/…          →      backend/modules/reporte/…
projects/auditoria/…        →      backend/modules/auditoria/…
projects/migracion/…        →      backend/modules/migracion/…
libs/…                      →      libs/…  (las mismas)
```

Cada `routes/*.py` sigue siendo el de ese módulo. Buscás `administracion.py` donde siempre.

---

## Puertos que ya tenías

El API escucha en **8000**. Para que un `.env` del front viejo (o un bookmark) no se rompa, Compose publica los mismos números de antes, todos al mismo proceso:

| Cómo lo llamabas | Puerto de entonces | Hoy |
|---|---|---|
| `cpat-autenticacion` | 8000 | 8000 (y `/oauth`, `/docs`) |
| `cpat-administracion` | 8001 | 8001 → mismo API |
| `cpat-caracterizacion` | 8002 | 8002 → mismo API |
| `cpat-transaccion` | 8003 | 8003 → mismo API |
| `cpat-contenido` | 8004 | 8004 → mismo API |
| `cpat-migracion` | 8005 | 8005 → mismo API |
| `cpat-auditoria` | 8006 | 8006 → mismo API |
| `cpat-reporte` | 8007 | 8007 → mismo API |

En el front, `API_OAUTH`, `API_USUARIOS`, `API_CARAC`, … pueden seguir existiendo. Si apuntan a `http://127.0.0.1:8000` o a `8001`–`8007`, es el mismo backend.

Workers: mismos oficios (`administracion`, `auditoria`, `caracterizacion`, `reporte`). En `docker ps` los nombres se parecen a los de antes (`cpat-administracion-worker`, …).

---

## Cómo levantarlo (como el `docker compose up` de siempre)

```bash
./scripts/dev-up.sh          # menú: Docker, host, tu Postgres, workers
# o, si ya sabés:
./scripts/dev-up.sh --stack docker
```

Un solo `.env` en la raíz (gitignored), no uno por `projects/…`. Redis sigue llamándose `cpat-redis`.

Swagger **único**: http://127.0.0.1:8000/docs (antes cada MS tenía el suyo). Login: `GET /oauth`, igual que el módulo autenticacion.

Poetry **una vez** en la raíz (`poetry install`), no adentro de cada proyecto.

---

## Qué no tenés que reaprender

- Contratos HTTP: `/usuarios`, `/periodos`, `/caracterizacion`, `/transacciones`, `/contenidos`, `/reports`, `/auditoria`
- ClaveÚnica: `CLAVE_UNICA_*`, callback en el API
- `check_permission`, `db-connector`, `log-connector`, `auditoria_service`
- Colas RQ por módulo

Mapa con secuencias: [mapa-del-sistema.md](mapa-del-sistema.md). Laptop: [local-env.md](local-env.md).

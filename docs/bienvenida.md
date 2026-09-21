# Bienvenida · un API, esta estructura

El negocio de CPAT es el que ya conoces. Lo que cambió —y es lo que hay que usar de ahora en adelante— es la **arquitectura**: un proceso Flask, un host, un `.env` y un solo Swagger.

Antes cada módulo corría como microservicio (varios contenedores, varios puertos). Hoy todo eso vive en **este** API, en el puerto **8000**. Si el front o un script todavía apuntan a `:8001` o a un nombre como `cpat-administracion`, hay que cambiarlos para que hablen con este proceso.

```
Dónde estaba el código              Dónde se trabaja ahora
projects/<modulo>/<modulo>/   →     backend/modules/<modulo>/
projects/<modulo>/app.py      →     ya no: la aplicación se crea en backend/app.py
un .env por proyecto          →     un .env en la raíz de este repo
poetry en cada projects/      →     poetry una sola vez, en la raíz
Swagger en cada microservicio →     GET /docs en :8000
```

Los archivos `routes/*.py` de cada módulo siguen existiendo. Cambió el paquete de importación: ahora es `backend.modules.administracion…` (y lo mismo para el resto).

---

## Cómo se habla con el API

| | |
|---|---|
| En tu notebook | `http://127.0.0.1:8000` |
| En el ambiente cert | `https://cpat.cert.digital.gob.cl` |
| Login | `GET /oauth` (el mismo contrato de siempre: ClaveÚnica) |
| Swagger | `GET /docs` |
| Front | `API_BASE` y `API_OAUTH` (y el resto de `API_*` si existen) apuntan a **ese** host, puerto **8000** |

Los workers (reportes, integración, tareas) son un contenedor por oficio, con nombres como `cpat-worker-administracion`. Usan la **misma** imagen que el API; lo que cambia es la variable `WORKER_MODULE`.

---

## Cómo levantarlo

El camino de todos los días (API en tu máquina, Redis en Docker, Postgres de cert) está en [guia-del-desarrollador.md](guia-del-desarrollador.md), sección 2:

```bash
./scripts/dev-up.sh --stack host-env-db
```

Hace falta VPN y un `.env` con la base de cert (`scripts/env.local`, fuera de git). La base de Docker solo crea el schema `cpat` vacío: el login no encuentra un RUT. No se simula un microservicio por puerto.

Otras pilas: [local-env.md](local-env.md). Atlas de casos de uso: [mapa-del-sistema.md](mapa-del-sistema.md) (un paso por dibujo).

# Smoke cert

Panel: [https://cpat.cert.digital.gob.cl/_smoke](https://cpat.cert.digital.gob.cl/_smoke)

Sirve para ver **si cert opera** (API, front, Redis, S3) y **qué corregir** cuando una fila falla. No sustituye el login de ClaveÚnica ni escribe datos de negocio a propósito.

El JWT de prueba **no se imprime** en el HTML. Vive en el campo Token de tu navegador (15 min, mint del smoke). El SPA de cert usa access de 4 h (el módulo autenticacion no pasa `refresh_token` en el redirect).

---

## En un minuto

1. **Firmar token** (barra de arriba). RUT de prueba `44444444`, perfil `1` (admin), institución la del whoami (en cert suele ser `578`).
2. **Hacer la guía** (8 pasos). Ahí un **200** sí significa que el flujo se puede ejercer.
3. Abre una fila: **Qué pasó** / **Qué corregir**. En POST, PUT o PATCH hay un **recuadro JSON**.
4. Si el API dice que falta un campo, el recuadro lo deja en `null`. Complétalo y pulsa **Probar**.

| Marca | Significa |
|---|---|
| **OK** | Esa fila cumplió su contrato. |
| **AVISO** | Respondió, pero hay deuda (legado público, doc de ayuda ausente, etc.). |
| **FALLO** | Hay que corregir código, dato de cert, o el JSON de la fila. |

---

## Pestañas

| Pestaña | Qué mira | Resultado bueno |
|---|---|---|
| **Guía** | 8 pasos: health → SPA → sesión → home → usuarios → transacciones → reportes → refresh | 200 en cada paso |
| **Sesión** | Cómo se firma el JWT de prueba y `GET /usuarios/{rut}` | 200 de ficha |
| **Puerta** | Candado (sin Bearer) y listados con sesión | GET listado: **200**. Escritura **sin** token: **401** (candado, no es que la firma haya fallado) |
| **Negocio** | Mismas URLs que el SPA, con JWT + `rut` / `oae` / `perfil` | GET: **200**. Escritura: **400 de regla de negocio**, no de campo ausente |
| **Infra** | Redis, workers RQ, IRSA, bucket | PONG, 4 workers, prefijos S3 |
| **Ambiente** | Mapa cert vs devel/prod (un host, ALB, un Flask) | Lectura; no es una prueba |

**Probar esta pestaña** nombra esa pestaña en la barra (`Puerta · ejecutando 8/40`). Las filas de las otras pestañas se quedan; no entran en el porcentaje.

---

## Cómo leer una fila

Cada fila es un flujo (health, alta de usuario, documentos, …). Al abrirla ves:

- **Flujo / auth / qué se espera** — contrato.
- **Qué pasó / qué corregir** — diagnóstico, no un dump crudo.
- **Curl** — copiable; el Bearer se inyecta desde el campo Token.
- **Cuerpo** — respuesta del API (secretos recortados).
- **JSON de esta prueba** (solo POST/PUT/PATCH) — el body que se manda al pulsar Probar.

El JSON se guarda en este navegador (`sessionStorage`). Un JSON inválido no dispara la prueba: corrige el recuadro.

### Escrituras: 400 no es todo lo mismo

El catálogo manda un body **completo** que debe fallar por **regla de negocio** (correo inválido, `fecha_fin` anterior a `fecha_inicio`, `publication_date` vacío, archivo `.txt` en vez de `.xlsx`). Así **no hay INSERT ni cola**.

| Respuesta | Lectura | Qué hacer |
|---|---|---|
| 400 *Missing data for required field* / *Campo X es obligatorio* y **X no iba en el JSON** | El body no cubre el formulario | Completa `X` en el recuadro (aparece en `null`) y **Probar** |
| 400 email, fechas al revés, extensión ≠ xlsx, `publication_date: ""` (la clave **sí** iba) | Schema a propósito | Nada: es el resultado bueno |
| 200 en POST/PUT/PATCH | El smoke habría creado o mutado el recurso | **FALLO** — no debe escribir |
| 401 con Bearer en un GET de listado | JWT, secret o TTL | Volver a **Firmar token** |
| 401 en escritura de **Puerta** | Esa fila no envía Bearer | Candado OK |
| 403 | Sesión llegó; institución/perfil no alcanzan. Si el cuerpo dice *Falta header Current-path* o el log de la API dice *módulo … no está en …*, a la fila le falta o le sobra `current_path` en el catálogo | Ajusta 578 / 1 (o el whoami real), o el `current_path` de la fila |
| 422 | Faltan headers `rut` / `oae` / `perfil` o no son enteros | Completa la barra |

`oae_id: "{oae}"` en el catálogo se interpola y se manda como **entero** (marshmallow `Int()`).

### Filas que nunca se ejercen con JWT

Aunque edites el JSON, estas filas **no** mandan Bearer: encolar o mutar cert no es una prueba.

- `POST /integracion/tramites` (RNT)
- `POST /superset`
- `PATCH /proceso/periodos/…/oaes/…`
- delete de archivo de transacciones, notificaciones, uploads con id que el panel no tiene

---

## Códigos HTTP (resumen)

| Status | En este panel |
|---|---|
| 200 | GET de negocio opera. En escritura es FALLO. |
| 400 / 415 | Schema. Ver tabla de escrituras. |
| 401 | Candado o JWT inválido (mira si esa fila envía Bearer). |
| 403 | Rol/institución. |
| 404 | Path mal publicado, o recurso de ayuda no cargado en cert. |
| 422 | Headers webargs. |
| 500 | Excepción del handler. Abre la fila; no es el candado. |

---

## Endpoints del pod smoke

El release `cpat-smoke` (misma imagen que el API, `python -m backend.smoke --idle`) publica:

| Ruta | Uso |
|---|---|
| `GET /_smoke` | Este panel |
| `GET /_smoke/view.json` | HTML de pestañas para pintar sin recargar |
| `GET /_smoke/json` | Última corrida (no `/_smoke.json`: el front lo pinta 404) |
| `GET /_smoke/catalog.json` | Instituciones y perfiles (con JWT) |
| `POST /_smoke/token.json` | Firma el access de prueba |
| `POST /_smoke/probe/{id}.json` | Una fila. Body opcional: `{"json_body": {…}}` |
| `POST /_smoke/tab/{puerta\|negocio\|infra\|sesion\|guia}.json` | Una pestaña |
| `POST /_smoke/guia.json` / `run.json` / `sesion.json` | Guía, todo, whoami |

Ingress order **15** = `/_smoke`. Order 20 = API. Order 100 = front.

---

## CLI (respaldo)

```bash
# Firmar JWT (no lo pegues en tickets ni en git)
kubectl -n cpat-cert exec deploy/cpat-smoke -- \
  /opt/pysetup/.venv/bin/python -c "from backend.smoke import mint_access_token; print(mint_access_token('44444444'))"

# Re-correr el contrato in-cluster
kubectl -n cpat-cert exec deploy/cpat-smoke -- \
  /opt/pysetup/.venv/bin/python -m backend.smoke
```

El workflow de `cert` también pega `--public-only` contra el ALB.

---

## Archivos

| Pieza | Archivo |
|---|---|
| Runner HTTP + JWT + bind del body | `backend/smoke.py` |
| Catálogo de filas y veredictos | `backend/smoke_catalog.py` |
| Panel HTML | `backend/smoke_ui.py` |
| Tests del JSON / campos faltantes | `tests/test_smoke_body.py` |
| Helm | `backend/helm/values-cpat-smoke-cert.yaml` |

Tests: `python3 -m unittest tests.test_smoke_body` (no pega a RDS ni encola).

Cert **no usa Envoy**. Login real: ClaveÚnica → `/callback/claveunica`. `POST /auth/local` es 404.

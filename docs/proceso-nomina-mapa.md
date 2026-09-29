# CPAT cert · mapa proceso → nómina

Plan de revisión del candado de periodo, de las comunicaciones legado MS → monolito, y de cada pantalla que lo toca.

Fecha de corte del código: 14 sep 2026. Ramas `cert` (`cpat-ms-backend-api`, `cpat-front`). Host `https://cpat.cert.digital.gob.cl`. Namespace `cpat-cert`. **Cert no usa Envoy.**

No hay tabla `proceso` ni `proceso_institucion`. La UI “Procesos” opera sobre `cpat.periodos` + `cpat.periodos_instituciones`.

---

## 0. Cómo usar este documento

Orden obligatorio:

1. Candado de periodo (secciones 1–6). Si esto está mal, el resto de la nómina miente.
2. Inventario de funcionalidad (sección 7). Una fila = un contrato a probar en cert.
3. Defectos (sección 8) solo se corrigen con evidencia de 1–2 (SQL + `/estado-periodo` + un PUT de formulario). No “arreglar” políticas de perfil ni invertir `hasNotAccess`.

No cachear `GET /estado-periodo`. No dump de prod. No secretos en git/chat. No encolar RNT/Superset desde smoke (`NON_OPERATE_IDS`).

---

## 1. Qué muestran las capturas (14-09-2026)

| Captura | Pantalla | Lectura en código |
|---|---|---|
| Gestión → Procesos | Lista de periodos (id 12 “Prueba periodo actualización”, 14-09-2026 11:22–23:19) | `GET /periodos`. El lápiz abre `GET /periodos/{id}/oaes`. |
| Nómina landing | Tres tipos (PA común / PA específica / Otras tramitaciones) + combo institución | Tipo **filtra preguntas** (`aplicacion` `solo_pa` / `pa_tramite` / `solo_tramite`). **No** abre el periodo. Combo institución solo perfiles 1/6/7. |
| Tabla nómina | Chip **Pendiente** en todos los PA | Columna `procedimiento_administrativo.estado`. Nace Pendiente. Pasa a Completado solo si el PUT manda `is_complete` y el front calculó percent **exactamente** `'100.0'`. |
| Editor Identificación | Nombre / Descripción / Área grises. 93,9 %. Última actualización 21 oct 2024. Menú: Usuarios(as) y Soporte electrónico con aviso; el resto check | Input `:disabled="!question.habilitada"`. Avisos = `SectionsList.getStatusIcon` (cliente, **no** filtra `habilitada`). El 93,9 % es avance sobre preguntas habilitadas (si hay) o sobre todas las obligatorias. |

El admin **no** “recorre” la nómina al programar. Programa un periodo; la institución (editor/CTD/AI) recorre las secciones. El tipo de registro solo cambia **qué preguntas existen**, no el candado.

---

## 2. Tres pantallas que la gente llama “programación”

| UI | Ruta SPA | API | Efecto real |
|---|---|---|---|
| Periodos de actualización | `/management/periods` | `POST/PUT /periodos` | Calendario, flag `transacciones`, `preguntas_deshabilitadas`, RQ apertura (mail) y cierre (códigos + `close_period`). **Aquí se elige qué campos se habilitan.** |
| Procesos | `/management/processes` | `PATCH /proceso/periodos/{id}/oaes/{oae}` | Toggle de **una** OAE: si estado ∈ {1,3,6} → 7 cerrado `habilitado=false`; si no → 1 abierto `habilitado=true`. **No toca preguntas.** El body del front se descarta. |
| Tareas programadas | `/management/scheduledtasks` | `GET/DELETE /tareas-programadas/tareas` | Inventario RQ. Borrar un job **no** reabre campos. |

Hay un **cuarto** camino, no está en Gestión → Procesos:

| UI | Ruta | API | Efecto |
|---|---|---|---|
| Inicio · estado del periodo | `/` (`PeriodState.vue`) | `PATCH /periodos/{id}/oaes` **con body** `{estado, habilitado, oae_id}` | Máquina de estados 1–7. Cerrar exige todos los PA Completado. Estados 4/5/7 fuerzan `habilitado=false`. Dispara notificaciones in-process. |

Confundir Procesos (toggle DGD) con Inicio (flujo CTD/autoridad) es la causa más frecuente de “lo abrí y no se habilita”.

---

## 3. Cadena de habilitación (una sola)

```
POST /periodos
  → cpat.periodos
  → cpat.periodos_instituciones  (TODAS las OAE vigentes, habilitado=true, estado=1)
  → cpat.preguntas_deshabilitadas (complemento de lo tildado en el diálogo)
  → RQ enqueue_at fecha_inicio (notificación 3)
  → RQ enqueue_at fecha_fin (iterate_insertion_codes → close_period)

PATCH /proceso/periodos/{id}/oaes/{oae}     [Gestión → Procesos]
  → solo periodos_instituciones.estado / habilitado / fecha_cierre

PATCH /periodos/{id}/oaes                   [Inicio, CTD/AI]
  → periodos_instituciones + notificaciones
  → _check_open_period: tiene que existir un periodo con fecha_inicio≤hoy≤fecha_fin

GET /estado-periodo?oae_id=&modulo=caracterizacion|transacciones
  → get_period: fecha_inicio < now ORDER BY fecha_fin DESC LIMIT 1   ← UN ganador
  → si fecha_fin pasó y excepcion=false → cerrado (no cae al periodo anterior)
  → si excepcion=true y OAE no habilitada → cerrado
  → si OAE no habilitada → preguntas_habilitadas=[]
  → si estado_id=2 → habilitado=false (forzado)
  → modulo=transacciones: periodo_abierto = periodos.transacciones AND oae.habilitado

HeaderUser (layout default, no /auth/profile)
  → GET /estado-periodo → sessionStore.period.{habilitado, periodo_id, estado_id, …}

GET /caracterizacion/formulario/pregunta/{codigo}
  → HTTP loopback GET {PERIODOS_SRV_URL}  (= http://cpat-api:8000/estado-periodo)
  → reenvía Authorization + rut/oae/perfil
  → si ≠200 / timeout / schema → default {periodo_id:0, periodo_abierto:false, preguntas_habilitadas:[]}
  → _check_edicion_pregunta_habilitada:
       edit_allowed=false → false
       lista vacía + edit_allowed → true (admin “todo editable”)
       pregunta ∉ lista → false

FormQuestion.onMounted (perfil ≠ 1)
  → si API habilitada=true, pisa con sessionStore.period.habilitado

InputsText :disabled="!props.disabled"  y  :disabled="question.habilitada"
  → habilitada false = campo GRIS
```

### 3.1 Tablas

| Tabla | Rol |
|---|---|
| `cpat.periodos` | Calendario, `habilitado` global, `excepcion`, `transacciones`, `perfil_cierre`, jobs RQ |
| `cpat.periodos_instituciones` | Candado **por OAE**: `habilitado`, `estado` FK `estado_periodos`, `fecha_cierre` |
| `cpat.preguntas_deshabilitadas` | `(periodo_id, pregunta_id)` — lo **no** tildado en Periodos |
| `cpat.estado_periodos` | Catálogo 1–7 |
| `cpat.preguntas` | Schema; `aplicacion`; `seccion`; `etiqueta_pregunta` |
| `cpat.respuestas` | Respuestas del PA |
| `cpat.procedimiento_administrativo` | `estado` Pendiente \| Completado \| Eliminado; tipo PA/PT/TR |

### 3.2 Estados `estado_periodos`

| ID | Nombre | Formulario | Toggle Procesos |
|---|---|---|---|
| 1 | En proceso | Editable si OAE habilitada | Cierra → 7 |
| 2 | En validación por la autoridad | `PeriodStatus` fuerza `habilitado=false` | **Abre → 1** (rompe el flujo autoridad) |
| 3 | Rechazado por la autoridad | Editable | Cierra → 7 |
| 4 | Aprobado por la autoridad | `PATCH /periodos/.../oaes` cierra | Abre → 1 |
| 5 | Enviado por el CTD | Cierra | Abre → 1 |
| 6 | Habilitado por la DGD | Editable | Cierra → 7 |
| 7 | Cerrado por la DGD | `preguntas_habilitadas=[]` | Abre → 1 |

Botones en Procesos: “Cerrar proceso” si `state_id ∈ {1,3,6}`; “Abrir proceso” en cualquier otro.

### 3.3 Perfiles en el editor

| Perfil | `edit_allowed` (API) | Front |
|---|---|---|
| 1 Admin | true salvo PA Eliminado | **No** pisa `habilitada`. Lista vacía ⇒ todo editable. Lista no vacía ⇒ respeta deshabilitadas. |
| 2 CTD / 3 AI / 4 Editor | true solo si estado OAE ∈ {En proceso, Rechazado autoridad, Habilitado DGD} | Si API dice true, pisa con `sessionStore.period.habilitado`. Guardar solo si `period.habilitado`. |
| 6 IG / 7 IM | según política de módulo | Listado con `filtro-pa`; no son el editor típico del formulario. |
| 8 | equipo CTD | `blockedByMissingTeam` si `teamCount===0`. |

`/auth/profile` **no** llama `/estado-periodo`. HeaderUser espera `oae_id` numérico.

---

## 4. Comunicaciones legado MS → cert

En devel/prod cada módulo era un servicio. En cert el mismo Flask registra todos los blueprints. **El candado no se inlinó**: caracterización, transacciones y contenidos siguen haciendo `requests.get` a `PERIODOS_SRV_URL`.

Helm cert (`values-cpat-api-cert.yaml` / worker):

| Env | Valor cert | Callers vivos |
|---|---|---|
| `PERIODOS_SRV_URL` | `http://cpat-api:8000/estado-periodo` | `caracterizacion/actions/periodos_service.py`, `transaccion/business/periodos_service.py`, `contenido/utils/periodos_service.py` |
| `PERIODS_SRV_URL` | igual | `reporte/utils/helpers.py` — **muerto** (`return True` antes del GET) |
| `CARACTERIZACION_URL` | `http://cpat-api:8000/caracterizacion/verificar-registros` | `verify_registries_complete_service` — **sin callers** |
| `CONTENIDOS_URL` | `http://cpat-api:8000` | `connect_to_content_services`: POST HTTP **comentado**; usa `send_auto_notification` in-process |
| `CPAT_TRX_ELIMINAR_ARCHIVO` | `http://cpat-api:8000/transacciones/archivo` | `formulario._purge_transactions` DELETE (cambio de canal digital) |
| `URL_GESTOR_CODIGO` | `https://codificador.digital.gob.cl` | worker `administracion` al `fecha_fin` |

Timeout loopback: `PERIODOS_TIMEOUT` default 5 s. JWT se reenvía; si el hop interno llega sin `Authorization` → 401 → default cerrado.

Workers (RQ, Redis `cpat-cert`):

| Worker | Cola | Relación con el candado |
|---|---|---|
| `cpat-api-worker-administracion` | `administracion_process` + scheduler | Cierre al `fecha_fin`: códigos + `close_period` (`periodos.habilitado=false` **y** todas las filas OAE). Mails de apertura. Histórico. |
| `cpat-api-worker-auditoria` | `auditoria` | Bitácora. No abre campos. |
| `cpat-api-worker-caracterizacion` | `rnt_integracion` | RNT externo. No abre campos. |
| `cpat-api-worker-reporte` | reportes | Excel/CSV. `PERIODS_SRV_URL` muerto. |

`create_cron_job` en el POST de periodos **sí** está vivo (el comentario en `db_manager_periods.post` es el call interno; la ruta lo invoca después del insert). Si el worker no corre `with_scheduler=True`, `fecha_fin` no cierra.

---

## 5. Nómina: percent, avisos, Pendiente

### 5.1 Chip de la tabla

Front (`setRecordAnswer.service.js`): cada respuesta lleva `is_complete: percent == '100.0'` (string).

API (`actualiza_estado_formulario`): `true` → `Pendiente` → `Completado`; `false` → `Completado` → `Pendiente`. No hay estado “Validado”.

### 5.2 Barra 93,9 %

`record.store.getPercentAnswered`:

- Pool = obligatorias (`pregunta` no contiene “opcional”) **con** `habilitada`, o si esa lista está vacía, todas las obligatorias (para no mostrar 0 % con el form lleno y periodo cerrado).
- Respuesta cuenta si hay alternativa o texto (Q28 exige ambos y alternativa visible).
- `toFixed(1)` → `'93.9'` nunca dispara Completado.

### 5.3 Triángulos del menú

`SectionsList.getStatusIcon`:

- `informacion_adicional` siempre check.
- Resto: obligatorias de la sección **sin filtrar `habilitada`**.
- Una obligatoria deshabilitada e incompleta = aviso eterno **y** el percent puede no llegar a 100.0 si esa pregunta sigue en el pool.

Encaje con la captura: Identificación completa (check) pero gris (no editable). Usuarios / Soporte electrónico con aviso = obligatorias vacías en esas secciones. El 93,9 % es coherente con “casi todo respondido, no 100.0, chip Pendiente”.

### 5.4 Tipo de registro

Landing: PA común / PA específica / Otras tramitaciones → `tipo_procedimiento` PA / PT / TR. El schema GET pregunta filtra `preguntas.aplicacion`. Eso **no** habilita campos del periodo.

---

## 6. Verificación del candado (hacer primero)

Sustituir `<OAE>` por el id numérico de la institución de la captura (Hacienda). No pegar RUT ni JWT.

### 6.1 Quién gana `get_period`

```sql
SELECT id, nombre, fecha_inicio, fecha_fin, habilitado, excepcion, transacciones
FROM cpat.periodos
WHERE fecha_inicio < (NOW() AT TIME ZONE 'Chile/Continental')
ORDER BY fecha_fin DESC
LIMIT 5;
```

Esperado hoy: id 12 primero. Si `fecha_fin` ya pasó y `excepcion` es false, `/estado-periodo` responde cerrado **aunque existan otros periodos**.

### 6.2 OAE en ese periodo

```sql
SELECT pi.periodo_id, pi.oae_id, i.descripcion, pi.habilitado, pi.estado, ep.estado AS estado_nombre, pi.fecha_cierre
FROM cpat.periodos_instituciones pi
JOIN cpat.instituciones i ON i.id = pi.oae_id
JOIN cpat.estado_periodos ep ON ep.id = pi.estado
WHERE pi.periodo_id = 12
  AND pi.oae_id = <OAE>;
```

Cero filas → `periodo_oae` es `None` → 500 en `/estado-periodo` → loopback default cerrado. El POST de periodo inserta **todas** las vigentes; si Hacienda no está vigente o se creó después, no entra.

### 6.3 Preguntas deshabilitadas

```sql
SELECT pd.pregunta_id, p.seccion, p.etiqueta_pregunta, left(p.pregunta, 80)
FROM cpat.preguntas_deshabilitadas pd
JOIN cpat.preguntas p ON p.id_pregunta = pd.pregunta_id
WHERE pd.periodo_id = 12
ORDER BY p.seccion, p.etiqueta_pregunta;
```

Cruzar con Identificación (nombre, descripción, área) y con Usuarios / Soporte electrónico. Si están aquí, **Procesos → Abrir no las habilita**. Hay que `PUT /periodos/12` con otra lista.

### 6.4 Contrato HTTP

Con JWT de la sesión (no loguear el token):

```
GET /estado-periodo?oae_id=<OAE>&modulo=caracterizacion
```

Anotar: `periodo_id`, `periodo_abierto`, `habilitado`, `estado_id`, `len(preguntas_habilitadas)`, `caracterizacion_completado`.

Luego abrir el editor y en logs del API el GET **interno** al mismo path: status 200 vs 401/timeout.

### 6.5 PATCH Procesos

1. En UI, institución en estado 7: “Abrir proceso”.
2. Repetir 6.2 y 6.4. `habilitado` debe pasar a true, `estado` a 1, `preguntas_habilitadas` = todas menos deshabilitadas.
3. Recargar el SPA (HeaderUser solo corre en mount). Sin reload, `sessionStore.period.habilitado` queda viejo y el editor/CTD sigue gris.

### 6.6 Worker

Pod `cpat-api-worker-administracion` Running. Job RQ de cierre de id 12 a las 23:19 Chile. Si ya corrió, `close_period` dejó `habilitado=false` en todas las OAE: hay que reabrir (Procesos o `excepcion`).

### 6.7 Un PA

```sql
SELECT id, codigo, estado, tipo_procedimiento, fecha_actualizacion
FROM cpat.procedimiento_administrativo
WHERE codigo = 'TR-SUB00053-00052';
```

Guardar en el editor. Network: PUT `/caracterizacion/formulario/respuesta/{codigo}` → cada item `is_complete`. Si percent ≠ `'100.0'`, el chip sigue Pendiente **aunque** el menú esté en verde.

---

## 7. Inventario de funcionalidad (revisar cada una)

Leyenda de “candado”: si el módulo lee `/estado-periodo` o `period.habilitado`.

### 7.1 Auth y sesión

| # | Superficie | Contrato | Candado | Qué verificar |
|---|---|---|---|---|
| A1 | ClaveÚnica | Front `GET /oauth` → API `/callback/claveunica` → SPA `/auth/callback?token=&rut=` | no | `CLAVE_UNICA_REDIRECT_URI` = API. `BASE_URL` con `/`. |
| A2 | `/auth/profile` | Combo OAE+perfil | no | **No** llama `/estado-periodo`. |
| A3 | HeaderUser | `GET /estado-periodo` al montar layout | sí | Tras PATCH Procesos hace falta reload. Fallo → `habilitado:false`. |
| A4 | `blockedByMissingTeam` | perfiles 2/3/4/8 | no | Admin 1 e IG 6 no se miden por `teamCount`. Access-denied cierra sesión. |
| A5 | `/auth/local` | solo `ENVIRONMENT` local/dev/devel | no | En cert 404. |
| A6 | Políticas | `usePolicie` / `hasNotAccess` (nombre invertido) | no | No “arreglar” 403 inventando políticas. |

### 7.2 Gestión

| # | Superficie | Ruta SPA | API | Candado | Qué verificar |
|---|---|---|---|---|---|
| G1 | Instituciones | `/management/institutions` | `GET/POST /instituciones`, `PUT /instituciones/{id}` | no | Cache Redis `list:instituciones`. Alta **después** de un periodo: esa OAE no está en `periodos_instituciones` → 500/cerrado. |
| G2 | Ficha institución | `/management/institutions/institution/{oae}` | usuarios de esa OAE | no | No abre periodo. |
| G3 | Usuarios y perfiles | `/management/userandprofile` | `/usuarios`, `/perfiles`, `/grupos` | no | POST usuario → notificación in-process. PUT perfiles por módulo. |
| G4 | Nuevo / editar usuario | `.../newuser`, `.../edituser` | `POST/PUT /usuarios` | no | Headers rut/oae/perfil. |
| G5 | Periodos listado | `/management/periods` | `GET /periodos` | no | Misma tabla que Procesos. |
| G6 | Nuevo periodo | `/management/periods/newperiod` | `POST /periodos` | **escribe** el candado | Diálogo “Selección de preguntas”: tildado = habilitada; no tildado = `preguntas_deshabilitadas`. Checkbox “Todas…” **invertido** (al tildar escribe todas como deshabilitadas). Guardar del diálogo solo cierra el modal. RQ apertura+cierre. Inserta **todas** las OAE vigentes. Flag transacciones. |
| G7 | Editar periodo | `/management/periods/edit/{id}` | `GET/PUT /periodos/{id}` | **escribe** | Reemplaza `preguntas_deshabilitadas`. Reprograma jobs si cambian fechas. |
| G8 | Procesos listado | `/management/processes` | `GET /periodos` + ayuda contenido id 5 | no | `data.items[0]` (si el doc 5 falta → TypeError, mismo patrón que Ayuda). |
| G9 | Procesos detalle | `/management/processes/detail/...` | `GET /periodos/{id}/oaes` | toggle | “Cerrar” confirma; “Abrir” llama al toque. Body `{habilitado, estado}` se construye y **no se envía**. Estados 2/4/5 se fuerzan a 1. No exige PA Completado (eso es el otro PATCH). |
| G10 | Contenidos | `/management/contents` | `/contenidos/documentos`, ayuda, notificaciones, diagnóstico | no | S3 `documentos/`, presign región del **bucket**. `url_preview` same-origin. vue-pdf `{ data: Uint8Array }`. |
| G11 | Alta/edita recurso, instrucción, notificación, diagnóstico | `newcontent`, `editcontent`, `newinstruction`, `editinstruction`, `newnotification`, `editnotification`, `editdiagnosis` | POST/PATCH/PUT/DELETE contenidos | no | No hardcodear hosts devel/prod. |
| G12 | Notificaciones (módulo aparte) | `/management/notifications` | `/contenidos/notificaciones`, `enviar_notificacion` | no | Distinto de “Etapas”. |
| G13 | Etapas de notificaciones | `/management/loadnotification` | `/contenidos/notificaciones_automaticas`, `caracterizacion/notificador-etapa` | lateral | Disparo por cambio de estado de periodo (handler 2/3/5). |
| G14 | Auditoría listado | `/management/audit` | `GET /auditoria/registros` | no | Worker `auditoria`. |
| G15 | Auditoría detalle / secciones | `.../detail`, `.../sections` | `/auditoria/registros/detalle`, `/auditoria/filtros/seccion` | no | |
| G16 | Actualización CTD | `/management/loadctd` | status + update CTD | no | No es el candado de preguntas. |
| G17 | Carga RNT | `/management/loadrnt` | `/integracion/tramites` + status | no | Worker caracterizacion. No desde smoke. |
| G18 | Versionado | `/management/version` | backups caracterización | no | Prefijo S3 `versiones/`. |
| G19 | Carga masiva | `/management/upload` | `/carga-masiva/usuarios`, `/carga-masiva/caracterizacion`, plantillas, URLs S3 | no | Prefijos `cargas/usuarios`, `cargas/caracterizacion`. |
| G20 | Tareas programadas | `/management/scheduledtasks` | GET/DELETE `/tareas-programadas/tareas`, POST histórico | **cierre** | Confirmar job de id 12. Sin scheduler el periodo no cierra solo. |
| G21 | Ayuda (gestión) | `/management/help` | `/contenidos/ayuda` CRUD | no | `getContent` no leer `items[0]` a ciegas. |

### 7.3 Nómina

| # | Superficie | Ruta SPA | API | Candado | Qué verificar |
|---|---|---|---|---|---|
| N1 | Landing tipos | `/records` | contenidos ayuda; combo institución | no | Tres cards = PA/PT/TR. |
| N2 | Listado | tabla en `/records` | `GET /caracterizacion` o `GET /caracterizacion/{oae}` | no | `filtro-pa` **solo** 1/6/7. Editor no debe llamar ese GET (403 `NotAdminError`). Chip = `estado`. |
| N3 | Crear registro | botón | `POST /caracterizacion/{oae}` | `__check_periodos` (loopback `periodo_abierto`) | Nace Pendiente. Admin puede crear con periodo raro; no-admin necesita periodo abierto. |
| N4 | Borrar / restaurar | acciones tabla | `DELETE/PATCH /caracterizacion/{oae}/{pa}` | sí | Eliminado inhabilita preguntas. |
| N5 | Editor | `/records/form/{codigo}` | `GET .../respuesta/{id}` (200 `[]` si vacío) + `GET .../pregunta/{codigo}` | **sí** | Si respuesta 404 el SPA igual carga schema. |
| N6 | Identificación | sección | preguntas de esa `seccion` | habilitada | Captura: grises. Esperado editable solo si IDs ∈ `preguntas_habilitadas` y (admin o `period.habilitado`). |
| N7 | Marco normativo | | grupos clonables (fuentes) | habilitada | |
| N8 | Usuarios(as) | | | habilitada + avisos | Captura: aviso. Completar obligatorias **habilitadas**. |
| N9 | Soporte electrónico | | | habilitada + avisos | Captura: aviso. |
| N10 | Identidad digital | | | habilitada | |
| N11 | Notificaciones (form) | | | habilitada | No es el módulo Gestión notificaciones. |
| N12 | Datos y documentos | | grupo 43 clonable | habilitada | |
| N13 | Información adicional | | | siempre check en menú | |
| N14 | Q23 nivel digitalización | | emite `setNivel` | | Filtra preguntas hijas. |
| N15 | Q28 | | alternativa + texto | | Percent y avisos. |
| N16 | Integraciones | `select-option-integration` | `GET /integracion/data/{service}` | path armado en front | |
| N17 | Guardar | PUT respuesta | `is_complete` | percent `'100.0'` | |
| N18 | Tipo PA | `/records/type` | change type | `edicion_tipo_pa_habilitada` | No es el candado de periodo. |

### 7.4 Transacciones

| # | Superficie | API | Candado | Qué verificar |
|---|---|---|---|---|
| T1 | Listado `/transactions` | `GET /transacciones/datos`, archivo | `fetch_preguntas_habilitadas` modulo implícito caracterizacion en ese helper; la ruta de upload mira periodo transacciones | Editor **no** llama `/transacciones/filtro`. |
| T2 | Subida | `GET /transacciones/uploadurl` | `periodo_abierto` = flag `transacciones` AND OAE habilitada | Copy “Fuera de periodo” ≠ `create_transactions`. |
| T3 | Delete archivo | `DELETE /transacciones/archivo` | llamado también desde caracterización al cambiar canal | Loopback HTTP, JWT. |
| T4 | Validación | `GET /transacciones/validacion` | PA pendientes + archivo + meses | Alimenta `transacciones_completado` en `/estado-periodo`. |

### 7.5 Reportes, inicio, recursos, ayuda, estadísticas

| # | Superficie | Contrato | Candado | Qué verificar |
|---|---|---|---|---|
| R1 | Reportes SPA | ruta **`/reportes`** (Ingress `/reports` es API) | gate `view_reports` **no** `view_records` | Jobs + `error` en failed. Presign región del bucket. CT `Municipios`/`Municipalidad`. Worker 4Gi. |
| R2 | Inicio | PeriodState + stats home | `/estado-periodo` + PATCH oaes | CTD/AI cambian estado 1–7 aquí, no en Procesos. |
| R3 | Recursos | `/resources`, `/resources/view/{id}` | no | `url_preview`, vue-pdf Uint8Array, destroy loading task. |
| R4 | Ayuda pública | `/help` | no | FAQ / manuales / mesa. |
| R5 | Estadísticas | `/estadisticas` | `GET /reports/statistics/general/{oae}` | `fetchall()`, no iterable; no `.replace` sobre `tipo_registro` None. |
| R6 | Equipo | `/team` | `/grupos` | `blockedByMissingTeam`. |
| R7 | Settings | `/settings` | local | Tema / tamaño. |

### 7.6 Integraciones externas

| Destino | Quién | Cuándo | Relación con nómina |
|---|---|---|---|
| ClaveÚnica | autenticacion | login | ninguna |
| Codificador | worker administracion | `fecha_fin` | escribe códigos en PA; **cierra** el periodo |
| RNT | worker caracterizacion | carga RNT | no habilita campos |
| Superset | `POST /superset` | estadísticas | no encolar desde smoke |
| S3 `bucket-cpat-cert` | IRSA `cpat-api` | documentos, trx, reports, versiones | región del bucket, no `AWS_REGION` |

### 7.7 Redis

Cachea GET de tablas (`list:instituciones|usuarios|perfiles|grupos|periodos|procedimientos|formulario_*|documentos`, TTL ~180 s). **Prohibido** cachear `/estado-periodo`. Tras PATCH proceso, el listado de periodos puede estar fresco y el candado del formulario no: son keys distintas.

---

## 8. Defectos (evidencia en código; confirmar en cert antes de parchear)

| ID | Síntoma | Causa | Dónde | Relación con las capturas |
|---|---|---|---|---|
| D1 | Periodo de un día tapa al resto | `get_period` LIMIT 1 por `fecha_fin DESC` | `queries.py` | Id 12 gana. Al caducar **no** elige el de 2024: queda cerrado. |
| D2 | “Todas las preguntas seleccionadas” deshabilita todas | `@click` corre con v-model ya true → `setDisabledQuestions(todas)` | `ProcessesDialog.vue` (new + edit) | Identificación gris si se tildó el check. |
| D3 | Comparación de “todas” rota | `selectedQuestions.length == recordSchemaData.length` (objeto) | mismo archivo | El check “todas” nunca cuadra con la selección real. |
| D4 | Guardar del diálogo no persiste | solo `questionsDialog=false`; Cancelar tampoco revierte | mismo | Fácil guardar el periodo con lista stale. |
| D5 | Procesos ignora el body | `axios.patch(url, {})` | `periods.service.js` + `db_manager_process.py` | No hay “set abierto”; es toggle. Estados 2/4/5 → 1. |
| D6 | Dos PATCH incompatibles | `/proceso/...` vs `/periodos/.../oaes` | rutas administracion | Abrir en Procesos ≠ enviar a autoridad. |
| D7 | Loopback 401/timeout = form gris | default `preguntas_habilitadas=[]` | `periodos_service.py` ×3 | Editor/CTD grises aunque SQL esté bien. |
| D8 | `periodo_oae is None` | `.get` sin null-check | `PeriodStatus.get` | OAE creada después del periodo 12. |
| D9 | Avisos ignoran `habilitada` | `getStatusIcon` | `SectionsList.vue` | Usuarios/Soporte eternos si esas Q están deshabilitadas. |
| D10 | Completado es `'100.0'` | string exacta | `setRecordAnswer.service.js` | Tabla toda Pendiente con 93,9 %. |
| D11 | HeaderUser no refresca | solo `onMounted` | `HeaderUser.vue` | Tras Abrir proceso hay que recargar. |
| D12 | `estado_id==2` fuerza cerrado | `PeriodStatus.get` | `db_manager_periods.py` | Validación autoridad = campos grises. |
| D13 | Cierre RQ apaga todas las OAE | `close_period` | `code_generator.py` | A las 23:19 del 12 el candado cae aunque Procesos lo hubiera abierto. |
| D14 | `CARACTERIZACION_URL` muerto | función sin callers | `administracion.py` | El cierre “¿está completa la nómina?” no pasa por verificar-registros. |
| D15 | Ayuda Procesos `items[0]` | `processes/index/index.vue` | mismo patrón ya conocido | Página Procesos puede romper si falta doc 5. |

No tocar en este mapa: Pug, `hasNotAccess`, `view_reports` vs `view_records`, S3 región, OOM reportes (ya parcheados en esta línea).

---

## 9. Orden de implementación (cuando se pida código)

1. Confirmar 6.1–6.7 en cert (SQL + HTTP + un PA). Pegar aquí solo ids y booleanos, no JWT.
2. Si 6.3 muestra Identificación deshabilitada: corregir D2/D3/D4 y re-guardar periodo 12 (o el que gane `get_period`).
3. Si 6.4 es 401 interno: dejar de pegarle HTTP a `/estado-periodo` y llamar `PeriodStatus.get` in-process (mismo proceso, mismo JWT). Aplicar a caracterización, transacciones y contenidos.
4. Si 6.2 está cerrado y el usuario “abrió” en Procesos: D5/D11 (body real **o** dejar de fingir set; refrescar HeaderUser).
5. D1: `get_period` debe ignorar periodos ya caducados salvo `excepcion`, o no ganar un periodo de prueba de un día sobre la línea de trabajo.
6. D9: avisos y percent solo sobre obligatorias **habilitadas**.
7. Tests: loopback 200 vs 401; toggle 1↔7; diálogo “todas”; percent `'100.0'` vs `'93.9'`; OAE sin fila; `estado_id==2`.
8. PR con review humano (SGD §12). Rama `cert`. Sin feature/* salvo converger a `cert`.

---

## 10. Archivos ancla

| Pieza | Path |
|---|---|
| Toggle Procesos | `backend/modules/administracion/models/db_manager_process.py` |
| Periodo + `/estado-periodo` | `.../db_manager_periods.py` (`PeriodStatus.get`) |
| `get_period` / disponibles | `.../utils/queries.py` |
| Loopback | `backend/modules/caracterizacion/actions/periodos_service.py` (copias en transaccion y contenido) |
| Habilitada + save | `backend/modules/caracterizacion/bussines/formulario.py` |
| Cierre RQ | `.../administracion/scripts/code_generator.py` |
| Front Procesos | `cpat-front/pages/management/processes/detail/components/ProcessesTableDetail.vue` |
| Front diálogo | `cpat-front/pages/management/periods/newperiod/components/ProcessesDialog.vue` (y `periods/edit/...`) |
| Front candado input | `cpat-front/pages/records/form/components/FormQuestion.vue`, `components/Inputs/Text.vue` |
| Front percent / avisos | `stores/record.store.js`, `SectionsList.vue`, `setRecordAnswer.service.js` |
| Front periodo sesión | `components/layout/HeaderUser.vue`, `services/periods/getPeriodsStatus.service.js` |
| Helm URLs | `backend/helm/values-cpat-api-cert.yaml` |

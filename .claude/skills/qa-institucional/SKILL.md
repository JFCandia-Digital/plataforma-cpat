---
name: qa-institucional
description: >-
  Ejecuta QA institucional de punta a punta: preflight, healthcheck, typecheck,
  contratos de API, smoke E2E, WCAG AA, reportes y dictamen de compuerta.
  Usar cuando pidan probar, validar, hacer QA, revisar un cambio local,
  leer el último reporte o preparar evidencia de PR en local o staging.
---

# QA Institucional (SGD) — estándar de QA maestro

Este skill convierte la Guía Técnica SGD en un flujo determinista. El objetivo es evidencia reproducible y un dictamen honesto. Un FAIL real se reporta. Un verde artificial no se acepta.

## Principios no negociables

- Ambientes permitidos: `local` y `staging`/`cert`, en **solo lectura** cuando el ambiente es compartido.
- Producción bloqueada. Nunca uses datos reales de personas.
- Nunca imprimas, copies ni registres secretos, tokens, `.env`, `QA_TEST_RUT` ni credenciales.
- El skill **no levanta** servicios. Si un servicio no responde, detente.
- Flaky es defecto. Un test que pasa solo en reintento no es PASS.
- Local verde **no** cierra la compuerta de PR. Staging es la compuerta de merge.
- No debilites un test para obtener verde. No subas reintentos para ocultar inestabilidad.
- IA aprobada: Amazon Bedrock `us-west-2` con AWS SSO. Sin llaves estáticas.
- Si el usuario pide solo leer el último reporte, **no** vuelvas a correr la suite.

Detalle de ejecución: [references/operacion.md](references/operacion.md).  
Criterio de tests: [references/estandar-playwright-sgd.md](references/estandar-playwright-sgd.md).  
Cómo dictaminar: [references/dictamen-qa.md](references/dictamen-qa.md).

## 1. Elegir el trabajo pedido

| Pedido | Qué hacer |
| :--- | :--- |
| Validar local / shift-left / mi máquina | Config `qa.config.local.json`. Suite `test:local`. |
| Validar staging / compuerta PR | Config `qa.config.json`. Suite `npm test`. Solo lectura. |
| Leer el último reporte | Lee `results.json` y reportes. No reejecutes. |
| No hay suite | Modo Bootstrap. |
| Hay `git diff` sin cobertura | Modo Cobertura incremental, luego ejecución. |

Si el pedido es ambiguo, pregunta el ambiente **antes** de correr nada. Nunca mezcles una corrida local con un dictamen de staging, ni al revés.

## 2. Descubrir el repositorio

1. Confirma `qa.config.json`. En monorepo, confirma `qa/package.json` y `qa/tsconfig.json`.
2. Lee `AGENTS.md` y, si hace falta, `README.md` para puertos y comandos.
3. Determina el modo: Ejecución, Bootstrap o Cobertura incremental.
4. Revisa `git status` solo para saber si hay cambios; no alteres el repo salvo que el usuario pida generar tests o docs.

## 3. Preflight (fail-fast)

Desde la raíz del producto:

```bash
npx --yes tsx .claude/skills/qa-institucional/scripts/preflight.ts
npx --yes tsx .claude/skills/qa-institucional/scripts/preflight.ts qa.config.local.json
```

El preflight verifica, sin mostrar secretos:

- config existente y ambiente no productivo
- hosts permitidos
- suite y dependencias instaladas
- variables requeridas definidas
- en local, que `QA_TEST_RUT` exista en el entorno

Si el preflight falla, **detente** e informa la causa y el siguiente comando. No corras Playwright.

## 4. Healthcheck

```bash
npx --yes tsx .claude/skills/qa-institucional/scripts/healthcheck.ts
npx --yes tsx .claude/skills/qa-institucional/scripts/healthcheck.ts qa.config.local.json
```

Si un servicio falla: detén Playwright, informa servicio, URL y endpoint. El skill no reinicia Docker ni Nuxt.

## 5. Typecheck y Playwright

En Windows, si `just` no encuentra `sh`, usa `npm`/`npx` directo.

**Local**

```bash
npm --prefix qa run typecheck
npm --prefix qa run test:local
```

**Staging**

```bash
npm --prefix qa run typecheck
npm --prefix qa test
```

Reglas:

- Staging: solo GET/HEAD. No ejecutes `POST /auth/local` ni flujos autenticados de ClaveÚnica.
- Local: `QA_TEST_RUT` vive solo en el entorno. Nunca lo pegues en el reporte.
- Typecheck sucio impide cerrar en verde.

## 6. Reportes

Después de cada corrida nueva:

```bash
npm --prefix qa run report:dev
npm --prefix qa run report:html
```

Lee `qa/playwright-report/results.json`. Entrega el dictamen con [resources/report-template.md](resources/report-template.md).

Incluye siempre:

- ambiente validado y resultado del healthcheck
- passed / failed / flaky / skipped
- API, E2E y WCAG AA
- FAIL o flaky con comando de reproducción
- rutas de evidencia: `index.html`, `dashboard-dev.html`, `error-context.md`, traces, screenshots

## 7. Dictamen de QA maestro

Clasifica cada hallazgo antes de concluir. Usa [references/dictamen-qa.md](references/dictamen-qa.md).

| Clase | Significado | Compuerta |
| :--- | :--- | :--- |
| PASS | Todo verde, 0 flaky, ambiente correcto | Local: shift-left OK. Staging: apto para PR. |
| FAIL de producto | El ambiente bajo prueba no cumple | Bloqueado |
| FAIL de ambiente | Servicio caído, config o dato de prueba ausente | Bloqueado; no es bug de producto |
| FAIL de despliegue | Local pasa y staging falla el mismo caso | Bloqueado en staging; el arreglo puede estar solo en la rama |
| FLAKY | Falló y luego pasó en reintento | Bloqueado |
| BLOQUEADO | Preflight o healthcheck rojo | No hay dictamen de suite |

Nunca digas “listo para merge” si:

- solo corriste local
- staging no está en verde
- hay flaky
- el último `results.json` no corresponde al ambiente del dictamen

Si local pasa y staging falla, compara el código de la rama con lo desplegado. No inventes un bug nuevo si el arreglo ya está en la rama y staging aún sirve el build anterior.

## 8. Modo Bootstrap y cobertura

Úsalo solo si falta suite o hay cambios sin prueba.

1. Inspecciona `AGENTS.md`, `README.md`, `.env.example` y servicios. No leas `.env`.
2. Crea `qa.config.json` desde [resources/qa.config.example.json](resources/qa.config.example.json) si falta. Confirma puertos ambiguos.
3. Crea Playwright + TypeScript según el estándar SGD, con al menos un contrato/salud y un smoke con axe.
4. En cobertura incremental, cubre el riesgo del `git diff` con datos ficticios.
5. Typecheck limpio, luego vuelve al preflight.

No dupliques tests existentes. Revisa `qa/STEP-CATALOG.md` si existe.

## 9. Prohibido

- Apuntar a producción o a ClaveÚnica
- Imprimir secretos o RUT
- Declarar PASS con FAIL o flaky
- Relajar aserciones WCAG para pasar
- Levantar o desplegar ambientes compartidos
- Commitear, pushear o abrir PR salvo pedido explícito

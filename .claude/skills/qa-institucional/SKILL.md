---
name: qa-institucional
description: >-
  Ejecuta validaciones de QA (healthcheck, pruebas de API, smoke tests E2E y
  accesibilidad WCAG AA) sobre plataformas de la institución en ambientes
  locales o de staging (solo lectura) usando Playwright y TypeScript. Usar
  cuando el usuario pida probar, validar o hacer QA de una plataforma, revisar
  cambios locales o generar reportes de desarrollo/PR.
---

# QA Institucional (SGD)

Este skill estandariza la validación temprana de calidad en repositorios de productos (monorepos) durante el desarrollo y la preparación de PR, siguiendo los lineamientos de la Guía Técnica de Desarrollo SGD.

## Reglas de Entorno y Seguridad

- **Ambientes permitidos:** `local` y `staging` en modo **solo lectura**.
- **Ambientes bloqueados:** **nunca** apuntar a producción ni usar datos reales de producción.
- **Secretos:** nunca imprimir, registrar ni copiar valores de credenciales, tokens o llaves en consola, logs o reportes.
- **IA / Bedrock:** si se usa asistencia con Amazon Bedrock (`us-west-2`), operar mediante sesión temporal (`aws sso login`), sin llaves estáticas.

## Flujo de Ejecución

Sigue estos pasos en orden dentro del repositorio del producto:

### 1. Descubrir configuración y modo de operación
1. Busca `qa.config.json` en la raíz del repositorio actual (y verifica si existe `qa/package.json` y `qa/tsconfig.json` en monorepos con suite aislada). Si el objetivo es shift-left en la máquina del desarrollador y existe `qa.config.local.json`, úsalo para healthcheck y Playwright local. `qa.config.json` queda para staging / compuerta de PR.
2. Si existen `AGENTS.md` o `README.md`, léelos brevemente para conocer servicios, puertos, comandos de test y manejo de variables de entorno.
3. Determina el modo según el estado del repositorio:
   - **Modo Ejecución:** existe `qa.config.json` y una suite Playwright configurada. Continúa al paso 2.
   - **Modo Bootstrap (sin suite QA):** no existe `qa.config.json` ni tests Playwright. Ejecuta primero **Modo Generación de Pruebas (Bootstrap y Cobertura)**.
   - **Modo Cobertura incremental:** existe suite QA, pero hay cambios locales (`git diff`) sin pruebas asociadas. Propón o genera los tests faltantes antes de correr la suite completa.

### 2. Verificar variables de entorno (sin exponer secretos)
1. Revisa si `qa.config.json` o `.env.example` declaran variables requeridas (URLs de `frontend-web`, `backend-api`, `public-api` o usuarios de prueba).
2. Confirma que `.env` exista o que las variables estén definidas en el entorno, sin mostrar sus valores.
3. Valida explícitamente que el objetivo no sea producción.

### 3. Ejecutar Healthcheck de servicios
El skill **no levanta** servicios locales; asume que el desarrollador ya los inició o que el entorno objetivo está disponible.
1. Resuelve la ruta del config (`qa.config.local.json` en shift-left local, `qa.config.json` en staging) y ejecuta el healthcheck (relativo al skill: `./scripts/healthcheck.ts` vía `tsx`, o `npm --prefix <ruta-del-skill>/scripts run healthcheck -- <ruta-al-config>`).
2. Si algún servicio declarado no responde o reporta estado no saludable:
   - **Detén la ejecución** de Playwright.
   - Informa servicio, URL y endpoint de healthcheck que falló para diagnóstico inmediato.

### 4. Typecheck y ejecución con Playwright (API, E2E y Accesibilidad)
1. Verifica que las dependencias estén instaladas (`qa/node_modules` o `node_modules`).
2. Ejecuta typecheck antes de cerrar como verde (en monorepos con `qa/`: `npm --prefix qa exec -- tsc -p qa/tsconfig.json --noEmit`).
3. Ejecuta los comandos configurados (`npm --prefix qa test` en staging, `npm --prefix qa run test:local` en shift-left, `npx playwright test`, o scripts separados de API/E2E). En Windows, si `just` no encuentra `sh`, usa esos comandos `npm`/`npx` directamente.
4. Para estándares de aserciones, `storageState`, WCAG 2.1 AA (`@axe-core/playwright`) y manejo de *flaky tests*, consulta la referencia relativa al skill: `./references/estandar-playwright-sgd.md`.

### 5. Analizar resultados, generar reportes y aplicar compuerta de PR
1. Actualiza y lee la salida de Playwright junto con `qa/playwright-report/results.json` si existe.
2. Genera los reportes operativos cuando estén configurados en `qa/package.json`:
   - Consola para devs: `npm --prefix qa run report:dev`
   - Dashboard HTML offline: `npm --prefix qa run report:html` (`qa/playwright-report/dashboard-dev.html`)
3. **Política de *flaky tests*:** si algún test falló en el primer intento y pasó en un reintento, **no lo reportes como exitoso**. Márcalo explícitamente como defecto de inestabilidad (*flaky*).
4. **Compuerta de PR:** si hay `FAIL` o `FLAKY`, marca el estado como bloqueado para merge e incluye comandos de reproducción (`cd qa && npx playwright test <archivo.spec.ts>`).
5. Entrega el resultado final siguiendo la plantilla relativa al skill: `./resources/report-template.md`, incluyendo:
   - Estado de los healthchecks y entorno validado.
   - Resumen de API, E2E y accesibilidad (WCAG AA).
   - Detalle de fallos y *flaky tests* con rutas a evidencias (`index.html`, `error-context.md`, traces o screenshots).

---

## Modo Generación de Pruebas (Bootstrap y Cobertura)

Usa este flujo cuando el repositorio aún no tenga pruebas Playwright o existan cambios locales (`git diff`) sin cobertura:

1. **Bootstrap inicial (sin `qa.config.json`):**
   - Inspecciona `AGENTS.md`, `README.md`, `.env.example` y estructura de servicios para identificar puertos y endpoints de salud.
   - Crea `qa.config.json` desde la plantilla relativa al skill: `./resources/qa.config.example.json` (si hay ambigüedad, confírmala antes de continuar).
   - Crea la estructura inicial (`playwright.config.ts`, `tests/api/`, `tests/e2e/`) siguiendo `./references/estandar-playwright-sgd.md`, con al menos un test de contrato/salud de API y un smoke E2E con `@axe-core/playwright`.
2. **Cobertura incremental (`git status` / `git diff`):**
   - Identifica endpoints nuevos/modificados, cambios de UI o fixes.
   - Genera pruebas proporcionales al riesgo con datos ficticios y sin secretos.
3. **Validación previa:**
   - Verifica compilación limpia (`tsc -p <ruta-tsconfig> --noEmit`) antes de continuar con el **Paso 2**, **Paso 3** y **Paso 4**.
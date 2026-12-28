---
name: qa-institucional
description: >-
  Ejecuta validaciones de QA (healthcheck, pruebas de API, smoke tests E2E y
  accesibilidad WCAG AA) sobre plataformas de la institución en ambientes
  locales usando Playwright y TypeScript. Usar cuando el usuario pida probar,
  validar o hacer QA de una plataforma o de sus cambios locales.
---

# QA Institucional (SGD)

Este skill estandariza la validación temprana de calidad en repositorios de productos (monorepos) durante el desarrollo local, siguiendo los lineamientos de la Guía Técnica de Desarrollo SGD.

## Flujo de Ejecución

Sigue estos pasos en orden dentro del repositorio del producto:

### 1. Descubrir configuración y modo de operación
1. Busca `qa.config.json` en la raíz del repositorio actual.
2. Si existe `AGENTS.md` o `README.md`, léelos brevemente para conocer servicios, puertos locales, comandos de test y manejo de variables de entorno.
3. Determina el modo según el estado del repositorio:
   * **Modo Ejecución:** existe `qa.config.json` y una suite Playwright configurada. Continúa al paso 2.
   * **Modo Bootstrap (sin suite QA):** no existe `qa.config.json` ni tests Playwright. Antes de probar, ejecuta el flujo de la sección **Modo Generación de Pruebas (Bootstrap y Cobertura)**.
   * **Modo Cobertura incremental:** existe suite QA, pero el usuario pide validar cambios locales recientes (`git diff`) que aún no tienen pruebas asociadas. Genera o actualiza los tests faltantes antes de ejecutar la suite completa.

### 2. Verificar variables de entorno (sin exponer secretos)
1. Revisa si `qa.config.json` o `.env.example` declaran variables requeridas (ej. usuarios de prueba locales o URLs).
2. Verifica que `.env` exista o que las variables estén definidas en el entorno. **Nunca imprimas ni registres valores de credenciales, tokens o secretos.**
3. Confirma que no se apunte a ambientes productivos ni se utilicen datos reales de producción.

### 3. Ejecutar Healthcheck de servicios locales
El skill **no levanta** servicios locales; asume que el desarrollador ya los inició.
1. Ejecuta el script de healthcheck apuntando al `qa.config.json` del repositorio:
   - Desde la carpeta del proyecto actual, ejecuta `./scripts/healthcheck.ts` (vía `tsx` o `npm --prefix <ruta-del-skill>/scripts run healthcheck -- <ruta-al-qa.config.json>`).
2. Si algún servicio declarado no responde o reporta estado no saludable:
   - **Detén la ejecución** de Playwright.
   - Informa exactamente qué servicio, URL y endpoint de healthcheck falló para que el desarrollador lo levante o revise.

### 4. Ejecutar pruebas con Playwright (API, E2E y Accesibilidad)
1. Verifica que las dependencias del proyecto Playwright estén instaladas (`node_modules`).
2. Ejecuta los comandos configurados en `qa.config.json` (por defecto `npx playwright test`, o los scripts separados de API y E2E si están definidos).
3. Para el estándar de pruebas, autenticación (`storageState`), accesibilidad WCAG AA (`@axe-core/playwright`) y manejo de *flaky tests*, consulta [estandar-playwright-sgd.md](./references/estandar-playwright-sgd.md).

### 5. Analizar resultados y generar reporte
1. Revisa la salida de Playwright (y el reporte JSON/HTML si se generó).
2. **Política de *flaky tests*:** Si algún test falló en el primer intento y pasó en un reintento, **no lo reportes como exitoso**. Márcalo explícitamente como defecto de inestabilidad (*flaky*).
3. Entrega el resultado final siguiendo exactamente la estructura de [report-template.md](./resources/report-template.md), incluyendo:
   - Estado de los healthchecks.
   - Resumen de pruebas API, E2E y accesibilidad (WCAG AA).
   - Detalle de fallos y *flaky tests* con ruta a evidencias (screenshots, traces o logs).

---

## Modo Generación de Pruebas (Bootstrap y Cobertura)

Usa este flujo cuando el repositorio aún no tenga pruebas Playwright o cuando existan cambios locales (`git diff`) sin cobertura:

1. **Si no existe `qa.config.json` (Bootstrap inicial):**
   - Inspecciona `AGENTS.md`, `README.md`, archivos de entorno (`.env.example`) y la estructura del backend/frontend para identificar puertos locales y endpoints de salud.
   - Crea `qa.config.json` tomando como base `./resources/qa.config.example.json` (si algún puerto o ruta de healthcheck es ambiguo, confírmalo con el usuario antes de continuar).
   - Crea la estructura inicial de Playwright (`playwright.config.ts`, `tests/api/`, `tests/e2e/`) siguiendo [estandar-playwright-sgd.md](./references/estandar-playwright-sgd.md), incluyendo al menos un test de contrato/salud de API y un smoke test E2E con validación WCAG AA (`@axe-core/playwright`).
2. **Si existen cambios locales sin pruebas (Cobertura incremental):**
   - Revisa `git status` y `git diff` para identificar endpoints nuevos/modificados, flujos de UI o correcciones de bugs.
   - Propón o genera pruebas de regresión/contrato/E2E en Playwright proporcionales al riesgo del cambio, usando datos ficticios (nunca datos reales de producción) y sin incluir secretos.
3. **Validación previa:**
   - Verifica que el código de pruebas generado compile limpio (`npx tsc --noEmit`) antes de continuar con el **Paso 2** (Variables de entorno), **Paso 3** (Healthcheck) y **Paso 4** (Ejecución).

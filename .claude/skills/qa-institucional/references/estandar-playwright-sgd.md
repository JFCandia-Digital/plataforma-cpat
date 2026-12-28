# Estándar de Pruebas Playwright — SGD

Guía de referencia rápida para mantener consistencia en los tests de Playwright + TypeScript de los productos de la institución.

---

## 1. Tipos de pruebas cubiertos
1. **API / Contratos (`tests/api/`):**
   - Usar `APIRequestContext` de Playwright (`request` fixture).
   - Validar códigos de estado HTTP, estructura/tipos de respuesta y manejo de errores (`4xx`).
2. **Smoke tests E2E (`tests/e2e/`):**
   - Cubrir recorridos críticos de punta a punta (login, flujo principal, cierre/confirmación).
   - Preferir selectores resilientes (`getByRole`, `getByLabel`, `getByTestId`) sobre selectores CSS frágiles.
3. **Accesibilidad automatizada (WCAG AA):**
   - Integrar `@axe-core/playwright` (`AxeBuilder`) en las vistas principales de los flujos críticos.
   - Configurar tags `['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']`.
   - Reportar violaciones de severidad `critical` y `serious` como fallos de la prueba.

---

## 2. Autenticación modular (`storageState`)
* **Login propio (usuarios y roles):**
  - Implementar un setup project en Playwright que inicie sesión por API o UI una vez por rol (ej. `ciudadano`, `funcionario`, `admin`) usando variables de `.env` y guarde la sesión en `.auth/<rol>.json` (ignorado en `.gitignore`).
* **ClaveÚnica (ambiente de pruebas / local):**
  - Usar únicamente usuarios de prueba habilitados o el mock local configurado por el producto.
  - Si un entorno tiene CAPTCHA o protección anti-bot activa, **no intentar resolverlo ni evadirlo**; detener y reportar el bloqueo.

---

## 3. Reglas de calidad y estabilidad
* **Cero datos de producción:** Nunca usar RUTs, correos, tokens ni registros reales de personas en pruebas locales.
* **Flaky tests son defectos:** No ocultar tests inestables aumentando reintentos indefinidamente. Todo test que requiera reintento para pasar debe quedar marcado como *flaky* para su corrección.
* **Verificación estática:** Todo repositorio con suite Playwright en TypeScript debe pasar `npx tsc --noEmit` sin errores de tipos.

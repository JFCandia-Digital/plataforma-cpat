# Guía de prueba QA — Plataforma CPAT

Trabajo actual: **solo local**.  
No se sube nada al repo oficial `digital-gob-cl/plataforma-cpat` hasta que esté OK y te autoricen.

| Dato | Valor |
| :--- | :--- |
| Rama | `feat/qa-institucional-playwright` |
| Fork | `https://github.com/JFCandia-Digital/plataforma-cpat` |
| Repo local | `C:\Users\Juan Candia\Documents\Automatizaciones JFC\plataforma-cpat` |

---

## 1. Qué hay

| Pieza | Qué es | Local |
| :--- | :--- | :--- |
| `frontend/` | Nuxt / Vue | http://localhost:3000 |
| `backend/` | API Flask | http://localhost:8000 |
| `public-api/` | API pública | http://localhost:8001 |
| `qa/` | Playwright + TypeScript | se corre en terminal |

Archivos QA:

- Skill: `.claude/skills/qa-institucional/SKILL.md`
- Config local: `qa.config.local.json`
- Config staging: `qa.config.json`

Últimas corridas:

- Local: **19/19 PASS**, 0 flaky
- Staging: **30/31**. El FAIL de `pantalla de carga inicial` es del front publicado viejo. En esta rama esa pantalla ya está corregida.

Reglas:

- No usar producción
- No pegar `.env`, tokens, claves ni RUT
- Staging es solo lectura
- Flaky = defecto
- IA aprobada: Amazon Bedrock `us-west-2` con AWS SSO

---

## 2. Antes de empezar

Abre **3 terminales** y deja Docker Desktop encendido.

Ruta del repo:

```powershell
cd "C:\Users\Juan Candia\Documents\Automatizaciones JFC\plataforma-cpat"
```

Si Docker no aparece:

```powershell
$env:Path += ";C:\Program Files\Docker\Docker\resources\bin"
```

---

## 3. Terminal A — backend y API pública

```powershell
cd "C:\Users\Juan Candia\Documents\Automatizaciones JFC\plataforma-cpat"
$env:Path += ";C:\Program Files\Docker\Docker\resources\bin"
docker compose ps
```

Si no están arriba:

```powershell
just up-postgres
just migrate
```

Si `just` falla por `sh`, deja los contenedores arriba con Docker Compose.

Comprueba:

```powershell
Invoke-WebRequest http://localhost:8000/health -UseBasicParsing | Select-Object StatusCode
Invoke-WebRequest http://localhost:8001/health -UseBasicParsing | Select-Object StatusCode
```

Los dos deben dar `200`. No cierres esta terminal.

---

## 4. Terminal B — Nuxt

Déjala abierta:

```powershell
cd "C:\Users\Juan Candia\Documents\Automatizaciones JFC\plataforma-cpat\frontend"
npm run dev
```

Espera a que diga que está en `http://localhost:3000`.

---

## 5. Terminal C — SSO, prueba local y reportes

### 5.1 Entrar al repo

```powershell
cd "C:\Users\Juan Candia\Documents\Automatizaciones JFC\plataforma-cpat"
git status
git branch --show-current
```

Tienes que estar en `feat/qa-institucional-playwright`.

### 5.2 SSO, solo si vas a usar IA

```powershell
aws sso login
```

Cuando diga `Successfully logged in`, sigue.  
SSO no levanta Nuxt ni las APIs.

### 5.3 Comprobar Nuxt

```powershell
Invoke-WebRequest http://localhost:3000/ -UseBasicParsing | Select-Object StatusCode
```

Debe dar `200`. Si sale `connection refused`, Nuxt no está corriendo.

### 5.4 RUT de prueba local

En **esta misma** Terminal C:

```powershell
$env:QA_TEST_RUT = "12345678"
```

Cambia `12345678` por el cuerpo de **8 dígitos** de tu usuario local, sin guion y sin dígito verificador.

- Nunca uses un RUT de producción
- No lo pegues en Cursor, Claude, tickets ni reportes

### 5.5 Healthcheck local

```powershell
npx --yes tsx .claude/skills/qa-institucional/scripts/healthcheck.ts qa.config.local.json
```

Tienen que salir 3 `[OK]`:

- frontend-web → `http://localhost:3000/`
- backend-api → `http://localhost:8000/health`
- public-api → `http://localhost:8001/health`

Si alguno falla, para. No corras Playwright.

### 5.6 Typecheck y suite local

```powershell
cd qa
npm run typecheck
npm run test:local
```

Esperado hoy: **19 passed**, 0 failed, 0 flaky.

### 5.7 Reportes

Sigue dentro de `qa`:

```powershell
npm run report:dev
npm run report:html
start playwright-report\dashboard-dev.html
start playwright-report\index.html
```

Archivos:

- Consola: salida de `npm run report:dev`
- Dashboard: `qa/playwright-report/dashboard-dev.html`
- Playwright: `qa/playwright-report/index.html`
- JSON: `qa/playwright-report/results.json`

---

## 6. Si te piden la prueba con Cursor

1. Docker, backend, API pública y Nuxt arriba
2. `QA_TEST_RUT` definido en la terminal, sin pegarlo
3. Abre Cursor en `plataforma-cpat`
4. Pega:

```text
Usa el skill qa-institucional. Estamos en trabajo local, sin subir al repo oficial.
Valida shift-left: healthcheck con qa.config.local.json, typecheck y test:local.
No imprimas QA_TEST_RUT, secretos ni datos de .env.
Si hay FAIL o flaky, dime el test, la causa y el comando para reproducir.
Al final genera report:dev y report:html.
```

Si solo debe leer la última corrida:

```text
Usa el skill qa-institucional. Lee el último reporte local y confirma
estado, flaky y si la pantalla de carga inicial pasó.
No imprimas secretos ni RUT.
```

---

## 7. Si te piden la prueba con Claude Code y Bedrock

```powershell
cd "C:\Users\Juan Candia\Documents\Automatizaciones JFC\plataforma-cpat"
aws sso login
claude
```

Debe verse `Amazon Bedrock` y `us-west-2`.

Dentro de Claude pega:

```text
Usa el skill qa-institucional. Valida el ambiente local en modo shift-left:
healthcheck con qa.config.local.json, typecheck y test:local.
No imprimas QA_TEST_RUT, secretos ni datos de .env.
Genera report:dev y report:html, y dime si hay FAIL o flaky.
```

Después abre los reportes:

```powershell
cd "C:\Users\Juan Candia\Documents\Automatizaciones JFC\plataforma-cpat\qa"
npm run report:dev
npm run report:html
start playwright-report\dashboard-dev.html
start playwright-report\index.html
```

---

## 8. Si te piden staging

Staging no usa Nuxt local ni `QA_TEST_RUT`.

```powershell
cd "C:\Users\Juan Candia\Documents\Automatizaciones JFC\plataforma-cpat"
npx --yes tsx .claude/skills/qa-institucional/scripts/healthcheck.ts
cd qa
npm run typecheck
npm test
npm run report:dev
npm run report:html
start playwright-report\dashboard-dev.html
start playwright-report\index.html
```

Hoy staging puede salir **30/31**. Eso no significa que tu arreglo local esté mal: staging todavía no tiene el front de esta rama.

Pedido para Cursor o Claude en staging:

```text
Usa el skill qa-institucional contra staging, solo lectura.
Healthcheck con qa.config.json, typecheck y npm test.
No imprimas secretos. Reporta FAIL o flaky con el comando de reproducción.
```

No despliegues staging desde tu PC. Eso ocurre solo cuando autoricen el PR al repo oficial y se publique.

---

## 9. Qué mostrar si te piden evidencia

1. Healthcheck en verde
2. `typecheck` sin errores
3. Playwright: `19 passed` en local
4. `report:dev`
5. Dashboard HTML
6. Si hubo FAIL: captura, `error-context.md` y comando para reproducir

No muestres `.env`, tokens, `QA_TEST_RUT` ni datos reales.

---

## 10. Problemas frecuentes

| Síntoma | Qué hacer |
| :--- | :--- |
| `:3000` connection refused | `cd frontend` y `npm run dev` |
| `:8000` o `:8001` no responden | Encender Docker y levantar contenedores |
| `just` falla por `sh` | Usar `npm` / Docker directo en Windows |
| `POST /auth/local` 404 | Backend no está en `ENVIRONMENT=local`, o el RUT no existe |
| Login 404 con 9 dígitos | Dejar solo 8 dígitos, sin DV |
| Claude no usa Bedrock | `aws sso login` y abrir `claude` desde la raíz del repo |
| Staging 30/31 en carga inicial | Esperable hasta publicar el front de esta rama |

---

## 11. Orden corto para una demo local

### Terminal A

```powershell
cd "C:\Users\Juan Candia\Documents\Automatizaciones JFC\plataforma-cpat"
$env:Path += ";C:\Program Files\Docker\Docker\resources\bin"
just up-postgres
just migrate
```

### Terminal B

```powershell
cd "C:\Users\Juan Candia\Documents\Automatizaciones JFC\plataforma-cpat\frontend"
npm run dev
```

### Terminal C

```powershell
cd "C:\Users\Juan Candia\Documents\Automatizaciones JFC\plataforma-cpat"
aws sso login
$env:QA_TEST_RUT = "12345678"
npx --yes tsx .claude/skills/qa-institucional/scripts/healthcheck.ts qa.config.local.json
cd qa
npm run typecheck
npm run test:local
npm run report:dev
npm run report:html
start playwright-report\dashboard-dev.html
start playwright-report\index.html
```

Si piden IA: `claude` o Cursor, y el pedido del skill.

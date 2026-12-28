# Reporte de Validación QA

- **Plataforma:** `<nombre-plataforma>`
- **Ambiente:** `local`
- **Fecha / Hora:** `<YYYY-MM-DD HH:mm>`
- **Estado general:** `APROBADO` | `CON OBSERVACIONES (FLAKY / A11Y)` | `FALLIDO`

---

## 1. Pre-chequeo de Salud (Healthchecks)

| Servicio | URL consultada | Estado HTTP | Resultado |
| :--- | :--- | :--- | :--- |
| `<servicio>` | `<baseUrl><healthPath>` | `<200>` | `OK` / `FALLO` |

---

## 2. Resumen de Pruebas (Playwright)

- **Typecheck (`tsc --noEmit`):** `OK` / `ERROR`
- **Total ejecutados:** `<N>`
- **Exitosos:** `<N>`
- **Fallidos:** `<N>`
- **Inestables (*Flaky*):** `<N>` *(tratados como defecto según Guía SGD)*
- **Omitidos:** `<N>`

---

## 3. Hallazgos y Defectos

### Errores funcionales / API
- **[Nombre del test]** (`ruta/al/archivo.spec.ts`):
  - **Esperado:** ...
  - **Obtenido:** ...
  - **Evidencia:** `<ruta a screenshot / trace / log>`

### Accesibilidad (WCAG AA)
- **[Vista / Flujo]:** `<regla violada, impacto y elementos afectados>` (o *Sin violaciones críticas/serias detectadas*).

### Tests Inestables (*Flaky*)
- **[Nombre del test]:** Pasó solo tras reintento — requiere estabilización.

---

## 4. Evidencias y Próximos Pasos
- Reporte HTML de Playwright: `<ruta/a/playwright-report/index.html>`
- Recomendación: ...

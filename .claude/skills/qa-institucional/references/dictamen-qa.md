# Dictamen QA maestro

Usa estas reglas al cerrar una corrida. El dictamen debe poder defenderse con evidencia.

## 1. Confirma la fuente

Antes de hablar de PASS o FAIL:

1. ¿Qué ambiente se pidió?
2. ¿Qué config se usó?
3. ¿`results.json` corresponde a esa corrida?
4. ¿Healthcheck y typecheck se ejecutaron en este turno, o solo se leyó un reporte previo?

Si el JSON es de local y el pedido era staging, el dictamen es inválido. Hay que decirlo.

## 2. Semáforo

| Condición | Estado | Compuerta |
| :--- | :--- | :--- |
| Preflight o healthcheck rojo | BLOQUEADO | No correr suite |
| Typecheck rojo | FAIL | Bloqueado |
| `unexpected > 0` | FAIL | Bloqueado |
| `flaky > 0` | FLAKY | Bloqueado |
| Todo verde, 0 flaky, ambiente local | PASS local | Shift-left OK; merge aún no |
| Todo verde, 0 flaky, ambiente staging | PASS staging | Apto para PR |

Skipped se informa. Un skip inesperado en un flujo crítico se trata como riesgo, no como éxito silencioso.

## 3. Clasificar un FAIL

Pregunta en este orden:

1. **¿El servicio respondió?** Si no, es FAIL de ambiente.
2. **¿El test corrió contra el ambiente pedido?** Si no, es error de ejecución.
3. **¿Local pasa y staging falla el mismo caso?** Sospecha FAIL de despliegue: la rama puede tener el arreglo y el ambiente publicado no.
4. **¿El mismo error aparece en intento y reintento?** Es defecto reproducible, no flaky.
5. **¿Falló y luego pasó?** Es FLAKY, aunque el último intento esté verde.

## 4. Accesibilidad

- Axe WCAG 2.1 AA: `critical` y `serious` son FAIL.
- No excluyas un componente de producto para forzar verde.
- Sí puedes excluir overlays de desarrollo que no existen en staging, si el estándar del repo lo documenta.
- Axe no reemplaza revisión humana con teclado y lector de pantalla. Decláralo como límite, no como hallazgo cerrado.

## 5. Evidencia mínima de un FAIL

- nombre del test y archivo
- ambiente
- esperado vs real
- si falló también el reintento
- comando de reproducción
- `error-context.md`, screenshot o trace si existen

## 6. Lenguaje del dictamen

Di el ambiente, los números y la causa. Ejemplo:

> Staging: FAIL 30/31, 0 flaky. Único FAIL: pantalla de carga inicial. Local: PASS 19/19. El código de la rama ya corrige esa vista; staging aún sirve el front anterior.

No digas “casi verde”, “listo con observaciones” ni “flaky menor”.

## 7. Lo que un QA maestro no hace

- No cambia el test para que coincida con el bug
- No oculta un FAIL de staging porque local pasó
- No declara merge listo sin staging verde
- No culpa a Playwright si el healthcheck estaba rojo
- No pide datos reales de producción para destrabar un login

# periodos

Estado del periodo de una institución: lo mismo que responde
`GET /estado-periodo` de administración, pero llamable directo sin HTTP ni JWT.

```python
from backend.shared.periodos import obtener_estado_periodo, estado_periodo

# abre su propia conexión (db_connector)
respuesta, status = obtener_estado_periodo(oae_id=5, modulo='transacciones')

# o con un cursor ya abierto
with DbConnector() as cursor:
    respuesta, status = estado_periodo(cursor, 5, 'caracterizacion',
                                       rut=rut, headers=request.headers)
```

Dentro de una petición Flask (toma `rut`/`oae`/`perfil` de los headers, como el
antiguo loopback HTTP a `PERIODOS_SRV_URL`):

```python
from backend.shared.periodos import estado_periodo_actual, preguntas_habilitadas_actuales

body, status = estado_periodo_actual(oae_id, 'transacciones')
data = preguntas_habilitadas_actuales(oae_id)  # SIN_PREGUNTAS si no hay periodo
```

- `modulo`: `caracterizacion` | `transacciones`.
- `headers` con `perfil == '2'` marca `primer_ingreso = false` para `rut`/`oae`
  (igual que el endpoint).
- Devuelve `(dict, status)`: 400 módulo inválido, 404 institución inexistente,
  200 en otro caso (`PERIODO_CERRADO` si no hay periodo vigente para la institución).

Depende de `backend.shared.db_connector`, `pypika` y `pytz`.

Tests: `tests/test_periodos_estado.py`, `tests/test_periodos_consulta.py` y
`tests/test_periodos_lib.py` (el SQL es el mismo que el de administración).

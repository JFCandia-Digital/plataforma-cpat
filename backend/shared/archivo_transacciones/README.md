# archivo-transacciones

Elimina el archivo de transacciones de una institución: lo mismo que
`DELETE /transacciones/archivo?oae_id=`, pero llamable directo sin HTTP ni JWT.

```python
from backend.shared.archivo_transacciones import eliminar, eliminar_archivo_transacciones, borrar_archivo

# mismas validaciones y respuesta que el endpoint; abre su propia conexión
respuesta, status = eliminar(rut=rut, oae_header=oae, perfil=perfil, oae_id=oae_id)

# con un cursor ya abierto
respuesta, status = eliminar_archivo_transacciones(cursor, rut, oae, perfil, oae_id)

# solo borrar (BD + S3), sin validar perfil/permisos; False si no hay archivo
borrar_archivo(cursor, oae_id, rut)
```

Validaciones (en orden, como el endpoint):
1. perfil 1 pasa; los demás deben existir en `usuarios_instituciones_perfiles` (rut, oae, perfil) → si no, 403.
2. `accesos.borrar` del perfil en el módulo 5 → si no, 403.
3. perfiles 1/6/7 pueden borrar cualquier oae; 2/3/4/5/8 solo la del header → si no, 401.
4. sin registro en `archivo_transacciones` → 404.

Luego borra el registro y `s3://$S3_BUCKET_NAME/transacciones/cargas/<oae>/<nombre>.xlsx`.
Errores de BD/S3 en el borrado se loguean y la respuesta sigue siendo 200 (igual que hoy).

No registra auditoría: eso lo hace el decorador `@audit.web_audit` de la ruta.

Depende de `backend.shared.db_connector`, `pypika` y `boto3`.

Tests: `tests/test_archivo_transacciones.py` y `tests/test_archivo_transacciones_lib.py`.

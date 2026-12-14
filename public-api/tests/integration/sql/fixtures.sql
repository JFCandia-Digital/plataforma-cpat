-- Fixture de los tests de integración: un esquema cpat mínimo con datos sintéticos.
-- Lo ejecuta tests/integration/conftest.py en una base que termina en _test (nunca en cpat_local ni cpat_devel).
-- Sigue la estructura real de cpat_devel en la migración 0173: las 11 columnas de v_registros y la firma y las
-- columnas de f_transacciones_api, en el mismo orden y con los mismos tipos.

CREATE SCHEMA cpat;

-- En la base real es una vista (solo registros publicables); aquí es una tabla con la misma estructura.
CREATE TABLE cpat.v_registros (
    id integer,
    codigo character varying,
    tipo_procedimiento json,
    id_codificador bigint,
    institucion json,
    nomina json,
    fecha_creacion text,
    fecha_actualizacion text,
    vigencia text,
    fecha_fin_vigencia text,
    estado character varying
);

CREATE TABLE cpat.instituciones (
    id integer PRIMARY KEY,
    codigo character varying(50) NOT NULL UNIQUE,
    descripcion text,
    tipo character varying NOT NULL,
    vigente boolean NOT NULL,
    sigla character varying,
    ministerio_seguimiento character varying,
    fecha_actualizacion timestamp,
    updated_at timestamp
);

-- `formulario_interno` es una columna que el rol no puede leer.
CREATE TABLE cpat.preguntas (
    id_pregunta integer PRIMARY KEY,
    pregunta text,
    seccion text,
    aplicacion text,
    llave_api text,
    descripcion_api text,
    busqueda_api boolean,
    secuencia integer,
    fecha_actualizacion timestamp,
    tipo_respuesta_render text,
    formulario_interno text
);

CREATE TABLE cpat.alternativas (
    id_pregunta integer,
    id_alternativa integer PRIMARY KEY,
    labels text,
    descripcion_api text,
    orden_alternativa integer
);

-- Lo mínimo para el bloque del rol (docs/base_de_datos.md), los filtros de `nomina` y los validadores de caché.
CREATE TABLE cpat.procedimiento_administrativo (id integer PRIMARY KEY, fecha_actualizacion timestamp);
CREATE TABLE cpat.transacciones (anio integer, mes integer, cantidad integer, fecha_actualizacion timestamp);
CREATE TABLE cpat.respuestas (id_procedimiento integer, id_pregunta integer, id_alternativa integer, rut_creador integer);
CREATE TABLE cpat.canales (id integer PRIMARY KEY, canal character varying(50));
CREATE TABLE cpat.periodos (id integer PRIMARY KEY, fecha_inicio timestamp, fecha_fin timestamp);
CREATE TABLE cpat.periodos_instituciones (periodo_id integer, oae_id integer, estado integer);

-- Algo que el rol de la API no puede leer.
CREATE TABLE cpat.usuarios (id integer PRIMARY KEY, rut integer, correo text);

-- La función que envuelve cpat.f_transacciones_api. La API no la llama, pero el bloque del rol le da EXECUTE.
CREATE FUNCTION cpat.f_transacciones(_tipo_institucion integer, _id_institucion integer, _anio integer)
RETURNS TABLE (id_registro integer)
LANGUAGE sql STABLE
AS $$ SELECT NULL::integer WHERE false $$;

-- Los 12 meses de una fila, como los arma la función real: [{mes, cantidad}].
CREATE FUNCTION cpat.stub_meses(_cantidades bigint[])
RETURNS json
LANGUAGE sql IMMUTABLE
AS $$
    SELECT json_agg(json_build_object('mes', m.mes, 'cantidad', _cantidades[m.n]) ORDER BY m.n)
      FROM unnest(ARRAY['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre',
                        'octubre', 'noviembre', 'diciembre']) WITH ORDINALITY AS m(mes, n)
$$;

-- Las filas del stub (todas validadas, como las que deja la función real). Una función y no una tabla temporal: la
-- sesión de la API es de solo lectura.
CREATE FUNCTION cpat.stub_filas_transacciones()
RETURNS TABLE (
    id_institucion integer, nivel text, anio integer, id integer, codigo text, nombre text, canal text,
    vigencia_canal text, meses json, total bigint, vigencia text, estado text
)
LANGUAGE sql IMMUTABLE
AS $$
    SELECT * FROM (VALUES
        (600, 'nivel_central', 2025, 101, 'TR-AGP-00001', 'Permiso de prueba', 'digital', 'vigente',
         cpat.stub_meses(ARRAY[10,10,10,10,10,10,10,10,10,10,10,10]::bigint[]), 120::bigint, 'vigente', 'Completado'),
        (600, 'nivel_central', 2025, 101, 'TR-AGP-00001', 'Permiso de prueba', 'presencial', 'vigente',
         cpat.stub_meses(ARRAY[10,10,10,10,10,10,10,10,10,10,10,10]::bigint[]), 120::bigint, 'vigente', 'Completado'),
        (600, 'nivel_central', 2025, 102, 'PA-AGP-00002', 'Beca de prueba', 'presencial', 'vigente',
         cpat.stub_meses(ARRAY[5,5,5,5,5,5,NULL,NULL,NULL,NULL,NULL,NULL]::bigint[]), 30::bigint, 'vigente', 'Pendiente'),
        (600, 'nivel_central', 2025, 107, 'TR-AGP-00007', 'Permiso de prueba', 'digital', 'no_vigente',
         cpat.stub_meses(ARRAY[]::bigint[]), NULL::bigint, 'no_vigente', 'Eliminado'),
        (230, 'municipalidad', 2025, 103, 'PT-MUN-00003', 'Patente de prueba', 'telefonico', 'vigente',
         cpat.stub_meses(ARRAY[10,10,10,10,10,10,10,10,10,10,10,10]::bigint[]), 120::bigint, 'vigente', 'Completado'),
        (999, 'nivel_central', 2025, 900, 'TR-LEN-00900', 'Trámite lento', 'digital', 'vigente',
         cpat.stub_meses(ARRAY[10,10,10,10,10,10,10,10,10,10,10,10]::bigint[]), 120::bigint, 'vigente', 'Completado')
    ) AS v(id_institucion, nivel, anio, id, codigo, nombre, canal, vigencia_canal, meses, total, vigencia, estado)
$$;

-- Stub con la misma firma y las mismas columnas que la función real. Usa el primero que venga: registro,
-- institución o nivel; sin ninguno, error 22023. La institución 999 tarda 2 s (para probar el timeout).
CREATE FUNCTION cpat.f_transacciones_api(
    _anio integer,
    _nivel_institucion character varying DEFAULT NULL,
    _id_institucion integer DEFAULT NULL,
    _id_registro integer DEFAULT NULL,
    _codigo_registro character varying DEFAULT NULL
)
RETURNS TABLE (
    institucion json,
    id integer,
    codigo character varying,
    nombre text,
    canal character varying,
    vigencia_canal character varying,
    meses json,
    total bigint,
    vigencia text,
    estado character varying
)
LANGUAGE plpgsql STABLE
AS $$
#variable_conflict use_column
DECLARE
    _institucion integer := _id_institucion;
    _registro integer;
    _institucion_del_registro integer;
BEGIN
    IF _id_registro IS NOT NULL OR _codigo_registro IS NOT NULL THEN
        SELECT f.id, f.id_institucion INTO _registro, _institucion_del_registro
          FROM cpat.stub_filas_transacciones() f
         WHERE (_id_registro IS NULL OR f.id = _id_registro)
           AND (_codigo_registro IS NULL OR lower(trim(f.codigo)) = lower(trim(_codigo_registro)))
         LIMIT 1;
        IF _registro IS NULL
           OR (_id_institucion IS NOT NULL AND _id_institucion IS DISTINCT FROM _institucion_del_registro) THEN
            RETURN;
        END IF;
        _institucion := _institucion_del_registro;
    ELSIF _id_institucion IS NULL AND _nivel_institucion IS DISTINCT FROM 'nivel_central'
          AND _nivel_institucion IS DISTINCT FROM 'municipalidad' THEN
        RAISE EXCEPTION 'cpat.f_transacciones_api: falta un registro, _id_institucion o _nivel_institucion'
              USING ERRCODE = '22023';
    END IF;

    IF _institucion = 999 THEN
        PERFORM pg_sleep(2);
    END IF;

    RETURN QUERY
    SELECT json_build_object(
               'id', i.id,
               'codigo', i.codigo,
               'nombre', i.descripcion,
               'nivel', f.nivel,
               'codigo_ministerio', CASE WHEN f.nivel = 'nivel_central' THEN 'PE-MIN-00001' END,
               'ministerio', CASE WHEN f.nivel = 'nivel_central' THEN 'Ministerio de Prueba' END
           ),
           f.id,
           f.codigo::varchar,
           f.nombre::text,
           f.canal::varchar,
           f.vigencia_canal::varchar,
           f.meses,
           f.total,
           f.vigencia,
           f.estado::varchar
      FROM cpat.stub_filas_transacciones() f
      JOIN cpat.instituciones i ON i.id = f.id_institucion
     WHERE f.anio = _anio
       AND (_registro IS NULL OR f.id = _registro)
       AND CASE WHEN _institucion IS NOT NULL THEN f.id_institucion = _institucion
                ELSE f.nivel = _nivel_institucion END;
END;
$$;

-- Datos ---------------------------------------------------------------------------------------------------------

-- /instituciones publica solo las validadas (período en estado 4): 600, 230 y 610. El ministerio 1, la 620 (período
-- en estado 3) y la 999 no salen. `ministerio_seguimiento` es texto: un id, "sin dato" o NULL. La base guarda "" cuando
-- no hay sigla.
INSERT INTO cpat.instituciones (id, codigo, descripcion, tipo, vigente, sigla, ministerio_seguimiento,
                                fecha_actualizacion, updated_at) VALUES
    (1, 'PE-MIN-00001', 'Ministerio de Prueba', 'MIN', true, 'MINPRU', NULL, '2026-09-30 22:06:36', '2026-09-30 22:08:33'),
    (600, 'PE-AGN-00600', 'Agencia de Prueba', 'AGN', true, ' AGP ', '1', '2026-09-30 22:06:36', '2026-09-30 22:08:33'),
    (230, 'PE-MUN-00230', 'Municipalidad de Prueba', 'MUN', true, '', 'sin dato', '2026-09-30 22:06:36', '2026-09-30 22:08:33'),
    (610, 'PE-SER-00610', 'Servicio Antiguo', 'SER', false, NULL, '1', '2026-10-01 10:00:00', NULL),
    (620, 'PE-SER-00620', 'Servicio Sin Validar', 'SER', true, NULL, '1', '2026-09-30 22:06:36', '2026-09-30 22:08:33'),
    (999, 'PE-LEN-00999', 'Institución Lenta', 'SER', true, NULL, NULL, '2026-09-30 22:06:36', '2026-09-30 22:08:33');

-- Fechas en ISO 8601 con el offset de Chile: -03:00 en verano, -04:00 en invierno.
INSERT INTO cpat.v_registros (id, codigo, tipo_procedimiento, id_codificador, institucion, nomina, fecha_creacion,
                              fecha_actualizacion, vigencia, fecha_fin_vigencia, estado) VALUES
    (101, 'TR-AGP-00001', '{"id": "TR", "descripcion": "Otra Tramitación"}', 271224,
     '{"id": 600, "codigo": "PE-AGN-00600", "nombre": "Agencia de Prueba", "nivel": "nivel_central", "codigo_ministerio": "PE-MIN-00001", "ministerio": "Ministerio de Prueba"}',
     '{"caracterizacion": [{"id_pregunta": 2, "pregunta": "Nombre", "alternativas": [{"id_alternativa": null, "alternativa": "Permiso de prueba"}]}, {"id_pregunta": 15, "pregunta": "¿Tiene pago asociado?", "alternativas": [{"id_alternativa": 61, "alternativa": "Sí"}]}, {"id_pregunta": 42, "pregunta": "¿Requiere documentos?", "alternativas": [{"id_alternativa": 140, "alternativa": "Sí"}]}], "notificaciones": [{"respuestas": [{"id_pregunta": 36, "pregunta": "Etapa", "alternativas": [{"id_alternativa": 150, "alternativa": "Inicio"}]}]}], "interop": [{"respuestas": [{"id_pregunta": 43, "pregunta": "Medio", "alternativas": [{"id_alternativa": 160, "alternativa": "Interoperabilidad"}]}]}, {"respuestas": [{"id_pregunta": 43, "pregunta": "Medio", "alternativas": [{"id_alternativa": 161, "alternativa": "Papel"}]}]}], "marco_normativo": null}',
     '2024-01-10T09:00:00-03:00', '2026-11-16T11:35:03-03:00', 'vigente', NULL, 'Completado'),
    (102, 'PA-AGP-00002', '{"id": "PA", "descripcion": "Procedimiento administrativo de función común"}', NULL,
     '{"id": 600, "codigo": "PE-AGN-00600", "nombre": "Agencia de Prueba", "nivel": "nivel_central", "codigo_ministerio": "PE-MIN-00001", "ministerio": "Ministerio de Prueba"}',
     '{"caracterizacion": [{"id_pregunta": 42, "pregunta": "¿Requiere documentos?", "alternativas": [{"id_alternativa": 141, "alternativa": "No"}]}], "notificaciones": null, "interop": null, "marco_normativo": null}',
     '2023-05-01T10:00:00-04:00', '2025-01-01T08:00:00-03:00', 'vigente', NULL, 'Pendiente'),
    (103, 'PT-MUN-00003', '{"id": "PT", "descripcion": "Procedimiento administrativo de función específica"}', NULL,
     '{"id": 230, "codigo": "PE-MUN-00230", "nombre": "Municipalidad de Prueba", "nivel": "municipalidad", "codigo_ministerio": null, "ministerio": null}',
     '{"caracterizacion": [{"id_pregunta": 42, "pregunta": "¿Requiere documentos?", "alternativas": [{"id_alternativa": 140, "alternativa": "Sí"}]}, {"id_pregunta": 107, "pregunta": "Ingreso de solicitudes", "alternativas": [{"id_alternativa": 300, "alternativa": "En línea"}]}], "notificaciones": null, "interop": null, "marco_normativo": null}',
     '2025-03-03T12:00:00-03:00', '2025-06-01T09:30:00-04:00', 'vigente', NULL, 'Completado'),
    (104, 'XX-MUN-00004', '{"id": "XX", "descripcion": null}', NULL,
     '{"id": 230, "codigo": "PE-MUN-00230", "nombre": "Municipalidad de Prueba", "nivel": "municipalidad", "codigo_ministerio": null, "ministerio": null}',
     '{"caracterizacion": [], "notificaciones": null, "interop": null, "marco_normativo": null}',
     NULL, '2024-12-31T23:59:59-03:00', 'no_vigente', '2024-12-31T23:59:59-03:00', 'Eliminado'),
    (107, 'TR-AGP-00007', '{"id": "TR", "descripcion": "Otra Tramitación"}', NULL,
     '{"id": 600, "codigo": "PE-AGN-00600", "nombre": "Agencia de Prueba", "nivel": "nivel_central", "codigo_ministerio": "PE-MIN-00001", "ministerio": "Ministerio de Prueba"}',
     '{"caracterizacion": [], "notificaciones": null, "interop": null, "marco_normativo": null}',
     '2024-01-10T09:00:00-03:00', '2024-02-01T10:00:00-03:00', 'no_vigente', '2024-02-01T10:00:00-03:00', 'Eliminado');

-- Las mismas respuestas de `nomina`, más dos que no deben salir: la del registro 105 (no está en la vista) y una de
-- la pregunta 2 (de texto: no se filtra).
INSERT INTO cpat.respuestas (id_procedimiento, id_pregunta, id_alternativa, rut_creador) VALUES
    (101, 2, 999, 1), (101, 15, 61, 1), (101, 42, 140, 1), (101, 36, 150, 1), (101, 43, 160, 1), (101, 43, 161, 1),
    (102, 42, 141, 1),
    (103, 42, 140, 1), (103, 107, 300, 1),
    (105, 42, 140, 1);

-- Preguntas: `secuencia` en otro orden que `id_pregunta`; una sin llave_api (no sale);
-- aplicacion en solo_pa, solo_tramite, pa_tramite, '' y NULL; % y _ en el texto.
INSERT INTO cpat.preguntas (id_pregunta, pregunta, seccion, aplicacion, llave_api, descripcion_api, busqueda_api,
                            secuencia, fecha_actualizacion, formulario_interno) VALUES
    (11, '¿Requiere otras fuentes normativas?', 'normativa', 'solo_pa', 'requiere_otras_fuentes', 'Indique si aplica', true, 1, '2023-10-03 11:24:29', 'x'),
    (15, '¿Tiene pago asociado?', 'identificacion', 'pa_tramite', 'pago_asociado', 'Indique si hay pago', true, 3, '2023-10-03 11:24:29', 'x'),
    (18, 'Tipo de usuario', 'usuarios', 'solo_tramite', 'tipo_usuario', NULL, true, 2, '2023-10-03 11:24:29', 'x'),
    (20, 'Pregunta interna', 'interna', 'pa_tramite', NULL, NULL, true, 4, '2023-10-03 11:24:29', 'x'),
    (21, 'Detalle 100% digital_x', 'detalle', '', 'detalle_digital', 'Texto con % y _', false, 6, '2023-10-03 11:24:29', 'x'),
    (22, 'Otra pregunta con la misma llave', 'detalle', NULL, 'pago_asociado', NULL, false, 5, '2023-10-03 11:24:29', 'x');

-- `orden_alternativa` en desorden respecto de `id_alternativa`, con una NULL (va al final).
INSERT INTO cpat.alternativas (id_pregunta, id_alternativa, labels, descripcion_api, orden_alternativa) VALUES
    (15, 61, 'Sí', NULL, 2),
    (15, 62, 'No', 'No hay cobro', 1),
    (15, 63, 'No sabe', NULL, NULL),
    (18, 70, 'Personas', 'Personas naturales', 1),
    (18, 71, 'Empresas', NULL, 2);

INSERT INTO cpat.procedimiento_administrativo (id, fecha_actualizacion) VALUES (101, '2026-11-16 11:35:03');
INSERT INTO cpat.transacciones (anio, mes, cantidad, fecha_actualizacion) VALUES (2025, 1, 10, '2025-03-13 08:52:52');
INSERT INTO cpat.periodos (id, fecha_inicio, fecha_fin) VALUES (27, '2025-01-01', '2025-12-31');
INSERT INTO cpat.periodos_instituciones (periodo_id, oae_id, estado) VALUES
    (27, 600, 4), (27, 230, 4), (26, 610, 4), (27, 620, 3);
INSERT INTO cpat.usuarios (id, rut, correo) VALUES (1, 11111111, 'persona@example.invalid');

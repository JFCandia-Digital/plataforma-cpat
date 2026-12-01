-- Fixture de los tests de integración: un esquema cpat mínimo con datos sintéticos.
-- Lo ejecuta tests/integration/conftest.py en una base que termina en _test (nunca en cpat_local ni cpat_devel).
-- Generado a partir de la estructura real de cpat_devel (migración 0165): 50 columnas de v_registros y 37 de
-- t_transacciones, en el mismo orden y con los mismos tipos.

CREATE SCHEMA cpat;

-- En la base real es una vista; aquí es una tabla con la misma estructura.
CREATE TABLE cpat.v_registros (
institucion jsonb, validado_autoridad character varying(10), id integer, codigo character varying(50),
nombre text, tipo_procedimiento jsonb, soporte_electronico character varying(10), descripcion text, area_responsable text,
cargo_responsable text, tipo_inicio text, acto_inicio text, acto_termino text, producto_institucional text, numero_ley text,
url_ley text, requiere_otras_fuentes text, otras_fuentes_normativas jsonb, pago_asociado text, tipo_usuario text,
segmento_usuarios text, disponibilidad text, nivel_digitalizacion text, fecha_digitalizacion text, ingreso_solicitudes text,
canales_transaccionales jsonb, tipo_expediente text, interesados_acceden_expediente text, caracteristicas_expediente jsonb,
url_tramite text, url_ficha_chileatiende text, cantidad_plataformas text, alcance_plataformas text, origen_plataformas jsonb,
autenticacion_usuarios jsonb, autenticacion_funcionarios text, firma_electronica text, practica_notificaciones text,
etapas_notificacion jsonb, usa_notificador_estado text, requiere_documentos text, documentos_requeridos jsonb,
requiere_documento_notarial text, documento_notarial_nombre text, medio_comunicaciones_oficiales text, fecha_creacion text,
fecha_actualizacion text, vigencia text, fecha_fin_vigencia text, estado character varying
);

CREATE TABLE cpat.instituciones (
    id integer PRIMARY KEY,
    codigo character varying(50) NOT NULL UNIQUE,
    descripcion text,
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
    formulario_interno text
);

CREATE TABLE cpat.alternativas (
    id_pregunta integer,
    id_alternativa integer PRIMARY KEY,
    labels text,
    descripcion_api text,
    orden_alternativa integer
);

-- Lo mínimo para el bloque del rol (docs/base_de_datos.md) y los validadores de caché de transacciones.
CREATE TABLE cpat.procedimiento_administrativo (id integer PRIMARY KEY, fecha_actualizacion timestamp);
CREATE TABLE cpat.transacciones (anio integer, mes integer, cantidad integer, fecha_actualizacion timestamp);
CREATE TABLE cpat.respuestas (id_procedimiento integer, id_pregunta integer, id_alternativa integer, rut_creador integer);
CREATE TABLE cpat.canales (id integer PRIMARY KEY, canal character varying(50));
CREATE TABLE cpat.periodos (id integer PRIMARY KEY, fecha_inicio timestamp, fecha_fin timestamp);
CREATE TABLE cpat.periodos_instituciones (periodo_id integer, oae_id integer, estado integer);

-- Algo que el rol de la API no puede leer.
CREATE TABLE cpat.usuarios (id integer PRIMARY KEY, rut integer, correo text);

CREATE TYPE cpat.t_transacciones AS (
codigo_institucion character varying(30), nombre_institucion text, estado_registro text,
validado_autoridad character varying(10), validado_ctd character varying(10), tipo_institucion character varying(50),
detalle_tipo_institucion character varying(50), grupo_ltd character varying(50), sigla character varying(20),
region character varying(200), tipologia_subdere character varying(50), id_registro integer,
codigo_registro character varying(30), nombre_registro text, vigencia_canal character varying(50),
canal_transaccional character varying(50), enero character varying(50), febrero character varying(50),
marzo character varying(50), abril character varying(50), mayo character varying(50), junio character varying(50),
julio character varying(50), agosto character varying(50), septiembre character varying(50),
octubre character varying(50), noviembre character varying(50), diciembre character varying(50),
total character varying(50), estado_transaccion_id integer, estado_transaccion text, clasificacion_bid character varying(10),
afecta_ltd character varying(10), seguimiento_ltd text, nivel_institucion character varying(50), ministerio text,
codigo_ministerio character varying(50)
);

-- Stub con la misma firma que la función real. La institución 999 tarda 2 s (para probar el timeout).
CREATE FUNCTION cpat.f_transacciones(_tipo_institucion integer, _id_institucion integer, _anio integer)
RETURNS SETOF cpat.t_transacciones
LANGUAGE plpgsql STABLE
AS $$
BEGIN
    IF _id_institucion = 999 THEN
        PERFORM pg_sleep(2);
    END IF;
    RETURN QUERY
    SELECT (v.fila).*
      FROM (VALUES
        (600, 0, 2025, ROW('PE-AGN-00600', 'Agencia de Prueba', 'Completado', 'Sí', 'Sí', 'oculto', 'Servicio', 'G1', 'SIG', 'Metropolitana', 'oculto', 107, 'TR-AGP-00007', 'Permiso de prueba', 'Vigente', 'Canal digital', '10', '10', '10', '10', '10', '10', '10', '10', '10', '10', '10', '10', '120', 4, 'Informa transacciones', 'Sí', 'Sí', 'Sí', 'Nivel central', 'Ministerio de Prueba', 'PE-MIN-00001')::cpat.t_transacciones),
        (600, 0, 2025, ROW('PE-AGN-00600', 'Agencia de Prueba', 'Pendiente', 'Sí', 'Sí', 'oculto', 'Servicio', 'G1', 'SIG', 'Metropolitana', 'oculto', 102, 'PA-AGP-00002', 'Beca de prueba', 'Vigente', 'Canal presencial', '5', '5', '5', '5', '5', '5', 'Sin información', 'Sin información', 'Sin información', 'Sin información', 'Sin información', 'Sin información', '30', 4, 'Informa transacciones', 'Sí', 'Sí', 'Sí', 'Nivel central', 'Ministerio de Prueba', 'PE-MIN-00001')::cpat.t_transacciones),
        (600, 0, 2025, ROW('PE-AGN-00600', 'Agencia de Prueba', 'Completado', 'Sí', 'Sí', 'oculto', 'Servicio', 'G1', 'SIG', 'Metropolitana', 'oculto', 101, 'TR-AGP-00001', 'Permiso de prueba', 'Vigente', 'Canal presencial', '10', '10', '10', '10', '10', '10', '10', '10', '10', '10', '10', '10', '120', 4, 'Informa transacciones', 'Sí', 'Sí', 'Sí', 'Nivel central', 'Ministerio de Prueba', 'PE-MIN-00001')::cpat.t_transacciones),
        (600, 0, 2025, ROW('PE-AGN-00600', 'Agencia de Prueba', 'Completado', 'Sí', 'Sí', 'oculto', 'Servicio', 'G1', 'SIG', 'Metropolitana', 'oculto', 101, 'TR-AGP-00001', 'Permiso de prueba', 'Vigente', 'Canal digital', '10', '10', '10', '10', '10', '10', '10', '10', '10', '10', '10', '10', '120', 4, 'Informa transacciones', 'Sí', 'Sí', 'Sí', 'Nivel central', 'Ministerio de Prueba', 'PE-MIN-00001')::cpat.t_transacciones),
        (600, 0, 2025, ROW('PE-AGN-00600', 'Agencia de Prueba', 'Pendiente', NULL, 'Sí', 'oculto', 'Servicio', 'G1', 'SIG', 'Metropolitana', 'oculto', 102, 'PA-AGP-00002', 'Beca de prueba', 'Vigente', 'Canal digital', '10', '10', '10', '10', '10', '10', '10', '10', '10', '10', '10', '10', '120', 4, 'Informa transacciones', 'Sí', 'Sí', 'Sí', 'Nivel central', 'Ministerio de Prueba', 'PE-MIN-00001')::cpat.t_transacciones),
        (600, 0, 2025, ROW('PE-AGN-00600', 'Agencia de Prueba', 'Completado', 'No', 'Sí', 'oculto', 'Servicio', 'G1', 'SIG', 'Metropolitana', 'oculto', 101, 'TR-AGP-00001', 'Permiso de prueba', 'No vigente', 'Canal telefónico', '10', '10', '10', '10', '10', '10', '10', '10', '10', '10', '10', '10', '120', 4, 'Informa transacciones', 'Sí', 'Sí', 'Sí', 'Nivel central', 'Ministerio de Prueba', 'PE-MIN-00001')::cpat.t_transacciones),
        (230, 1, 2025, ROW('PE-MUN-00230', 'Municipalidad de Prueba', 'Completado', 'Sí', 'Sí', 'oculto', 'Servicio', 'G1', 'SIG', 'Metropolitana', 'oculto', 103, 'PT-MUN-00003', 'Patente de prueba', 'Vigente', 'Canal digital', '10', '10', '10', '10', '10', '10', '10', '10', '10', '10', '10', '10', '120', 4, 'Informa transacciones', 'Sí', 'Sí', 'Sí', 'Municipalidad', NULL, NULL)::cpat.t_transacciones),
        (230, 1, 2025, ROW('PE-MUN-00230', 'Municipalidad de Prueba', 'Eliminado', NULL, 'Sí', 'oculto', 'Servicio', 'G1', 'SIG', 'Metropolitana', 'oculto', 104, 'XX-MUN-00004', 'Trámite antiguo', 'Vigente', 'Canal presencial', '10', '10', '10', '10', '10', '10', '10', '10', '10', '10', '10', '10', '120', 4, 'Informa transacciones', 'Sí', 'Sí', 'Sí', 'Municipalidad', NULL, NULL)::cpat.t_transacciones),
        (999, 0, 2025, ROW('PE-LEN-00999', 'Institución Lenta', 'Completado', 'Sí', 'Sí', 'oculto', 'Servicio', 'G1', 'SIG', 'Metropolitana', 'oculto', 900, 'TR-LEN-00900', 'Trámite lento', 'Vigente', 'Canal digital', '10', '10', '10', '10', '10', '10', '10', '10', '10', '10', '10', '10', '120', 4, 'Informa transacciones', 'Sí', 'Sí', 'Sí', 'Nivel central', NULL, NULL)::cpat.t_transacciones)
      ) AS v(id_institucion, tipo, anio, fila)
     WHERE v.anio = _anio
       AND CASE WHEN _id_institucion > 0 THEN v.id_institucion = _id_institucion ELSE v.tipo = _tipo_institucion END;
END;
$$;

-- Datos ---------------------------------------------------------------------------------------------------------

INSERT INTO cpat.instituciones (id, codigo, descripcion, fecha_actualizacion, updated_at) VALUES
    (600, 'PE-AGN-00600', 'Agencia de Prueba', '2026-09-30 22:06:36', '2026-09-30 22:08:33'),
    (230, 'PE-MUN-00230', 'Municipalidad de Prueba', '2026-09-30 22:06:36', '2026-09-30 22:08:33'),
    (999, 'PE-LEN-00999', 'Institución Lenta', '2026-09-30 22:06:36', '2026-09-30 22:08:33'),
    -- Mismo nombre: buscar por nombre_institucion es ambiguo.
    (700, 'PE-DUP-00700', 'Servicio Repetido', '2026-09-30 22:06:36', '2026-09-30 22:08:33'),
    (701, 'PE-DUP-00701', 'Servicio Repetido', '2026-09-30 22:06:36', '2026-09-30 22:08:33');

INSERT INTO cpat.v_registros (id, institucion, validado_autoridad, codigo, nombre, tipo_procedimiento, descripcion, requiere_otras_fuentes, otras_fuentes_normativas, pago_asociado, tipo_usuario, nivel_digitalizacion, ingreso_solicitudes, canales_transaccionales, tipo_expediente, interesados_acceden_expediente, caracteristicas_expediente, origen_plataformas, autenticacion_usuarios, firma_electronica, practica_notificaciones, etapas_notificacion, usa_notificador_estado, requiere_documentos, documentos_requeridos, medio_comunicaciones_oficiales, fecha_creacion, fecha_actualizacion, vigencia, estado)
VALUES (101, '{"codigo": "PE-AGN-00600", "nombre": "Agencia de Prueba", "nivel": "Nivel central", "ministerio": "Ministerio de Prueba", "codigo_ministerio": "PE-MIN-00001"}'::jsonb, 'Sí', 'TR-AGP-00001', 'Permiso de prueba', '{"id": "TR", "descripcion": "Otra Tramitación"}'::jsonb, 'Permiso para probar la API.', 'Sí', '[[{"tipo": "Decreto"}, {"nombre": "Decreto 12"}, {"tipo": "Resolución"}], [{"tipo": "Ley"}]]'::jsonb, 'Sí', 'Personas', 'Digital', 'En línea', '["Canal digital", "Canal presencial"]'::jsonb, 'Electrónico', 'Sí', '["Foliado", "Indexado"]'::jsonb, '["Propia"]'::jsonb, '["ClaveÚnica", "Otra"]'::jsonb, 'Avanzada', 'Sí', '[{"etapa": "Inicio", "medio": "Electrónico"}, {"etapa": "Término", "medio": "Ambos medios"}]'::jsonb, 'Sí', 'Sí', '[[{"interopera": "Sí"}, {"documento": "Cédula"}], [{"interopera": "No"}]]'::jsonb, 'Correo electrónico', '2024-01-10 09:00:00', '2026-11-16 11:35:03', 'Vigente', 'Completado');
INSERT INTO cpat.v_registros (id, institucion, validado_autoridad, codigo, nombre, tipo_procedimiento, requiere_otras_fuentes, pago_asociado, tipo_usuario, nivel_digitalizacion, ingreso_solicitudes, tipo_expediente, interesados_acceden_expediente, firma_electronica, practica_notificaciones, usa_notificador_estado, requiere_documentos, medio_comunicaciones_oficiales, fecha_creacion, fecha_actualizacion, vigencia, estado)
VALUES (102, '{"codigo": "PE-AGN-00600", "nombre": "Agencia de Prueba", "nivel": "Nivel central", "ministerio": "Ministerio de Prueba", "codigo_ministerio": "PE-MIN-00001"}'::jsonb, 'Sí', 'PA-AGP-00002', 'Beca de prueba', '{"id": "PA", "descripcion": "Procedimiento administrativo de función común"}'::jsonb, 'No', 'No', 'Empresas', 'Papel', 'Presencial', 'Papel', 'No', 'Simple', 'No', 'No', 'No', 'Carta', '2023-05-01 10:00:00', '2025-01-01 08:00:00', 'Vigente', 'Pendiente');
INSERT INTO cpat.v_registros (id, institucion, validado_autoridad, codigo, nombre, tipo_procedimiento, requiere_otras_fuentes, pago_asociado, tipo_usuario, nivel_digitalizacion, ingreso_solicitudes, tipo_expediente, interesados_acceden_expediente, firma_electronica, practica_notificaciones, requiere_documentos, medio_comunicaciones_oficiales, fecha_creacion, fecha_actualizacion, vigencia, estado)
VALUES (103, '{"codigo": "PE-MUN-00230", "nombre": "Municipalidad de Prueba", "nivel": "Municipalidad", "ministerio": null, "codigo_ministerio": null}'::jsonb, 'Sí', 'PT-MUN-00003', 'Patente de prueba', '{"id": "PT", "descripcion": "Procedimiento administrativo de función específica"}'::jsonb, 'Sí', 'Sí', 'Personas', 'Mixto', 'En línea', 'Mixto', 'Sí', 'Simple', 'Sí', 'Sí', 'Correo electrónico', '2025-03-03 12:00:00', '2025-06-01 09:30:00', 'Vigente', 'Completado');
INSERT INTO cpat.v_registros (id, institucion, validado_autoridad, codigo, nombre, tipo_procedimiento, fecha_actualizacion, vigencia, fecha_fin_vigencia, estado)
VALUES (104, '{"codigo": "PE-MUN-00230", "nombre": "Municipalidad de Prueba", "nivel": "Municipalidad", "ministerio": null, "codigo_ministerio": null}'::jsonb, 'Sí', 'XX-MUN-00004', 'Trámite antiguo', '{"id": "XX", "descripcion": null}'::jsonb, '2024-12-31 23:59:59', 'No Vigente', '2024-12-31 23:59:59', 'Eliminado');
INSERT INTO cpat.v_registros (id, institucion, validado_autoridad, codigo, nombre, tipo_procedimiento, fecha_actualizacion, vigencia, estado)
VALUES (105, '{"codigo": "PE-AGN-00600", "nombre": "Agencia de Prueba", "nivel": "Nivel central", "ministerio": "Ministerio de Prueba", "codigo_ministerio": "PE-MIN-00001"}'::jsonb, NULL, 'TR-AGP-00005', 'Sin validar', '{"id": "TR", "descripcion": "Otra Tramitación"}'::jsonb, '2026-12-01 10:00:00', 'Vigente', 'Pendiente');
INSERT INTO cpat.v_registros (id, institucion, validado_autoridad, codigo, nombre, tipo_procedimiento, fecha_actualizacion, vigencia, estado)
VALUES (106, '{"codigo": "PE-AGN-00600", "nombre": "Agencia de Prueba", "nivel": "Nivel central", "ministerio": "Ministerio de Prueba", "codigo_ministerio": "PE-MIN-00001"}'::jsonb, 'Sí', NULL, 'Sin código', '{"id": "TR", "descripcion": "Otra Tramitación"}'::jsonb, '2026-12-01 10:00:00', 'Vigente', 'Pendiente');
INSERT INTO cpat.v_registros (id, institucion, validado_autoridad, codigo, nombre, tipo_procedimiento, fecha_creacion, fecha_actualizacion, vigencia, estado)
VALUES (107, '{"codigo": "PE-AGN-00600", "nombre": "Agencia de Prueba", "nivel": "Nivel central", "ministerio": "Ministerio de Prueba", "codigo_ministerio": "PE-MIN-00001"}'::jsonb, 'Sí', 'TR-AGP-00007', 'Permiso de prueba', '{"id": "TR", "descripcion": "Otra Tramitación"}'::jsonb, '2024-01-10 09:00:00', '2024-02-01 10:00:00', 'Vigente', 'Completado');

-- Preguntas: `secuencia` en otro orden que `id_pregunta`; una sin llave_api (no sale aunque busqueda_api sea true);
-- llave_api repetida; aplicacion en solo_pa, solo_tramite, pa_tramite, '' y NULL; % y _ en el texto.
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
INSERT INTO cpat.periodos_instituciones (periodo_id, oae_id, estado) VALUES (27, 600, 4), (27, 230, 4);
INSERT INTO cpat.usuarios (id, rut, correo) VALUES (1, 11111111, 'persona@example.invalid');

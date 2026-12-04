-- Seed mínimo de staging. Se corre a mano, después de `alembic upgrade head`.
-- apply.py y el entrypoint no lo invocan. No correrlo en production.
-- La sesión tiene que traer cpat.allow_staging_seed = on; si no, este bloque aborta.
--
-- Catálogos (perfiles, módulos, rutas, accesos, estado_periodos, preguntas,
-- instituciones reales, el periodo de 2023) los carga Alembic desde
-- migrations/sql_scripts/data/. Este archivo no los copia.
--
-- El RUT 44444444 ya viene en usuarios_data.csv con otro nombre y otro correo.
-- ON CONFLICT DO NOTHING dejaría esa fila. Por eso el usuario se reescribe
-- con los datos ficticios de abajo. El resto de filas de ese CSV no se toca.

DO $$
BEGIN
  IF current_setting('cpat.allow_staging_seed', true) IS DISTINCT FROM 'on' THEN
    RAISE EXCEPTION
      'Seed de staging detenido. En esta sesión: SET cpat.allow_staging_seed = ''on''';
  END IF;
END $$;

INSERT INTO cpat.usuarios (
  rut,
  digito_verificador,
  nombres,
  apellidos,
  correo,
  estado,
  fecha_creacion,
  fecha_actualizacion
) VALUES (
  44444444,
  '4',
  'Usuario Prueba',
  'Staging',
  'usuario.prueba@example.com',
  true,
  TIMESTAMPTZ '2026-01-01 00:00:00+00',
  TIMESTAMPTZ '2026-01-01 00:00:00+00'
)
ON CONFLICT (rut) DO UPDATE
SET digito_verificador = EXCLUDED.digito_verificador,
    nombres = EXCLUDED.nombres,
    apellidos = EXCLUDED.apellidos,
    correo = EXCLUDED.correo,
    estado = EXCLUDED.estado,
    fecha_actualizacion = EXCLUDED.fecha_actualizacion;

-- id 990001 no está en instituciones.csv (el máximo de esa carga es 4633).
-- padre 0 existe en esa carga. tipo es texto libre; 'Servicio' es uno de los valores que ya usa.
INSERT INTO cpat.instituciones (
  id,
  codigo,
  descripcion,
  fecha_inicio,
  tipo,
  padre,
  vigente,
  fecha_actualizacion,
  sigla,
  indicador_transformacion_digital
) VALUES (
  990001,
  'STG-FICTICIA',
  'Institución ficticia de staging',
  TIMESTAMPTZ '2026-01-01 00:00:00+00',
  'Servicio',
  0,
  true,
  TIMESTAMPTZ '2026-01-01 00:00:00+00',
  'STGPRU',
  false
)
ON CONFLICT (id) DO NOTHING;

-- fecha_fin posterior a la del único periodo que inserta periodos.csv (2023-08-01),
-- para que periodo_vigente() lo elija. perfil_cierre 1 = administrador.
INSERT INTO cpat.periodos (
  id,
  nombre,
  fecha_inicio,
  fecha_fin,
  habilitado,
  excepcion,
  creador,
  descripcion,
  perfil_cierre,
  transacciones
) VALUES (
  9001,
  'Staging 2026',
  TIMESTAMPTZ '2026-01-01 00:00:00+00',
  TIMESTAMPTZ '2026-12-31 23:59:59+00',
  true,
  false,
  44444444,
  'Periodo ficticio para staging.',
  1,
  true
)
ON CONFLICT (id) DO NOTHING;

-- estado 6 = 'Habilitado por la SGD' (migración 45eaba0aa39e).
INSERT INTO cpat.periodos_instituciones (periodo_id, oae_id, habilitado, estado)
VALUES
  (9001, 990001, true, 6),
  (9001, 23, true, 6)
ON CONFLICT (periodo_id, oae_id) DO NOTHING;

-- perfil 1 = administrador, el de PERFIL_ADMIN_ID en los values.
-- La fila (44444444, 23, 1) ya la inserta usuarios_perfiles.csv; esta suma la institución ficticia.
INSERT INTO cpat.usuarios_instituciones_perfiles (rut, oae_id, perfil_id, primer_ingreso)
VALUES (44444444, 990001, 1, false)
ON CONFLICT (rut, oae_id, perfil_id) DO NOTHING;

DO $$
DECLARE
  seq name;
BEGIN
  seq := pg_get_serial_sequence('cpat.instituciones', 'id');
  IF seq IS NOT NULL THEN
    PERFORM setval(seq::regclass, GREATEST((SELECT MAX(id) FROM cpat.instituciones), 1)::bigint);
  END IF;
  seq := pg_get_serial_sequence('cpat.periodos', 'id');
  IF seq IS NOT NULL THEN
    PERFORM setval(seq::regclass, GREATEST((SELECT MAX(id) FROM cpat.periodos), 1)::bigint);
  END IF;
END $$;

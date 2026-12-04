"""0156_elimina cpat.indicadores y vistas sin uso

Elimina objetos que ya no usa la plataforma:

- la tabla cpat.indicadores: solo la leían GET /reports/<id> y
  GET /reports?document=false, que el front dejó de llamar (commit be90ecb). La
  página de reportes usa /reports?document=true, que no toca indicadores;
- las vistas cpat.tramites_totales, cpat.proc_tramites_digitales y
  cpat.indicador_proc_adm_digitales, que solo nombraban las consultas guardadas
  en cpat.indicadores (indicadores 18, 20 y 22);
- la vista cpat.v_registros_bk, un respaldo temporal de cpat.v_registros.

Todo con IF EXISTS y sin CASCADE: en otro ambiente pueden no existir, y si algún
objeto depende de ellos la migración falla en vez de borrarlo. tramites_totales
se elimina antes que proc_tramites_digitales, de la que depende.

El downgrade recrea la tabla con sus 25 filas y las tres vistas de indicadores.
No recrea cpat.v_registros_bk: era un respaldo local, no parte del esquema.

Revision ID: 60aa2be28f7c
Revises: 319b5489c798
Create Date: 2026-11-19 22:00:00.000000

"""
import datetime

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "60aa2be28f7c"
down_revision = "319b5489c798"
branch_labels = None
depends_on = None

VISTAS_A_ELIMINAR = [
    "tramites_totales",  # depende de proc_tramites_digitales
    "proc_tramites_digitales",
    "indicador_proc_adm_digitales",
    "v_registros_bk",
]

# --- Para el downgrade -----------------------------------------------------------

TABLA_INDICADORES = """
CREATE TABLE cpat.indicadores (
    id integer NOT NULL,
    id_reporte integer,
    nombre character varying(255) NOT NULL,
    tipo character varying(255),
    visible boolean,
    query text,
    descripcion character varying(255),
    fecha_creacion timestamp without time zone NOT NULL,
    fecha_actualizacion timestamp without time zone NOT NULL,
    orden integer,
    query_percent text,
    CONSTRAINT indicadores_pkey PRIMARY KEY (id)
)
"""

SECUENCIA_INDICADORES = [
    "CREATE SEQUENCE cpat.indicadores_id_seq AS integer START WITH 1 INCREMENT BY 1 NO MINVALUE NO MAXVALUE CACHE 1",
    "ALTER SEQUENCE cpat.indicadores_id_seq OWNED BY cpat.indicadores.id",
    "ALTER TABLE ONLY cpat.indicadores ALTER COLUMN id SET DEFAULT nextval('cpat.indicadores_id_seq'::regclass)",
    "SELECT setval('cpat.indicadores_id_seq', (SELECT coalesce(max(id), 1) FROM cpat.indicadores))",
]

DESCRIPCION_PENDIENTE = "Descripción pendiente"

# Filas de cpat.indicadores al momento de eliminarla (25)
FILAS_INDICADORES = (
    [{'id': 1,
      'id_reporte': 1,
      'nombre': 'PA y trámites totales',
      'tipo': 'number',
      'visible': True,
      'query': "select count(*) from cpat.procedimiento_administrativo pa where pa.estado in ('Pendiente', "
               "'Completado')",
      'descripcion': 'Número de registros ingresado por un OAE en el módulo de Registro, independiente del tipo '
                     'de registro que este tenga. Estos corresponde a estado Completo o pendiente por completar, '
                     'los borrados o eliminados no deben ser considerados',
      'fecha_creacion': datetime.datetime(2023, 8, 3, 15, 34, 57),
      'fecha_actualizacion': datetime.datetime(2023, 8, 3, 15, 34, 59),
      'orden': 1,
      'query_percent': ''},
     {'id': 2,
      'id_reporte': 1,
      'nombre': 'Procedimiento administrativos',
      'tipo': 'number',
      'visible': True,
      'query': "select count(*) from cpat.procedimiento_administrativo pa where pa.tipo_procedimiento in ('PA', "
               "'PT') and pa.estado in ('Pendiente', 'Completado')",
      'descripcion': 'Número de registros clasificados como "Procedimientos administrativos" y "Procedimientos '
                     'administrativos y trámites"',
      'fecha_creacion': datetime.datetime(2023, 8, 3, 15, 38, 24),
      'fecha_actualizacion': datetime.datetime(2023, 8, 3, 15, 38, 25),
      'orden': 2,
      'query_percent': ''},
     {'id': 3,
      'id_reporte': 1,
      'nombre': 'Trámites',
      'tipo': 'number',
      'visible': True,
      'query': "select count(*) from cpat.procedimiento_administrativo pa where pa.tipo_procedimiento in ('TR') "
               "and pa.estado in ('Pendiente', 'Completado')",
      'descripcion': 'Número de registros clasificados como "Trámites"',
      'fecha_creacion': datetime.datetime(2023, 8, 3, 15, 39, 21),
      'fecha_actualizacion': datetime.datetime(2023, 8, 3, 15, 39, 23),
      'orden': 3,
      'query_percent': ''},
     {'id': 7,
      'id_reporte': 3,
      'nombre': 'PA y trámites con claveúnica',
      'tipo': 'number',
      'visible': True,
      'query': 'select count(*) from cpat.procedimiento_administrativo pa join cpat.respuestas r on pa.id = '
               "r.id_procedimiento where pa.tipo_procedimiento in ('PT', 'TR') and pa.estado in ('Pendiente', "
               "'Completado') and r.id_pregunta = 33 and r.id_alternativa = 118",
      'descripcion': 'Número de registros que responden la opción "claveúnica" en la pregunta Indique mecanismo '
                     'de autenticación digital',
      'fecha_creacion': datetime.datetime(2023, 8, 3, 15, 38, 24),
      'fecha_actualizacion': datetime.datetime(2023, 8, 3, 15, 38, 25),
      'orden': 1,
      'query_percent': ''},
     {'id': 8,
      'id_reporte': 3,
      'nombre': 'PA y trámites que interoperan',
      'tipo': 'number',
      'visible': True,
      'query': 'select count(*) from cpat.procedimiento_administrativo pa join cpat.respuestas r on '
               "r.id_procedimiento = pa.id where (r.id_alternativa = 213) and pa.estado in ('Pendiente', "
               "'Completado')",
      'descripcion': 'Número de registros que responden que interoperan a través de PISEE en la pregunta "¿Qué '
                     'medio utiliza para interoperar electrónicamente? Deben considerarse quienes marcan esta '
                     'opción',
      'fecha_creacion': datetime.datetime(2023, 8, 9, 8, 11, 15),
      'fecha_actualizacion': datetime.datetime(2023, 8, 9, 8, 11, 17),
      'orden': 2,
      'query_percent': ''},
     {'id': 9,
      'id_reporte': 3,
      'nombre': 'PA y trámites con expediente electrónico',
      'tipo': 'number',
      'visible': True,
      'query': 'select count(*) from cpat.respuestas r join cpat.procedimiento_administrativo pa on pa.id = '
               'r.id_procedimiento where r.id_pregunta = 28 and r.id_alternativa = 103 and pa.tipo_procedimiento '
               "in ('PA', 'TR') and pa.estado in ('Pendiente', 'Completado')",
      'descripcion': 'Número de registros que indiquen la opción "expediente electrónico" en la pregunta '
                     '"Indique si este registro cuenta con un expediente electrónico"',
      'fecha_creacion': datetime.datetime(2023, 8, 9, 8, 11, 42),
      'fecha_actualizacion': datetime.datetime(2023, 8, 9, 8, 11, 44),
      'orden': 4,
      'query_percent': ''},
     {'id': 10,
      'id_reporte': 3,
      'nombre': 'PA y trámites que envían notificaciones electrónicas',
      'tipo': 'number',
      'visible': True,
      'query': 'select count(sq.id_procedimiento) from (\n'
               '    select r.id_procedimiento, count(*)\n'
               '    from cpat.procedimiento_administrativo pa\n'
               '    left join cpat.respuestas r on pa.id = r.id_procedimiento\n'
               '    where (r.id_alternativa in (132, 133, 203, 205, 204, 206)) and (pa.tipo_procedimiento in '
               "('PA', 'PT', 'TR') and pa.estado in ('Pendiente', 'Completado'))\n"
               '    group by r.id_procedimiento\n'
               ') as sq where sq.count = 3',
      'descripcion': 'Número de registros que responden que envían notificaciones electrónicas. Para ello se '
                     'deben considerar todas las etapas que se sean seleccionadas por el OAE en la pregunta '
                     '"Indique en que etapas realiza notificaciones".',
      'fecha_creacion': datetime.datetime(2023, 8, 9, 8, 15, 6),
      'fecha_actualizacion': datetime.datetime(2023, 8, 9, 8, 15, 7),
      'orden': 5,
      'query_percent': ''},
     {'id': 11,
      'id_reporte': 3,
      'nombre': 'PA y trámites que envían comunicaciones oficiales entre órganos públicos',
      'tipo': 'number',
      'visible': True,
      'query': 'select count(*) from cpat.respuestas r join cpat.procedimiento_administrativo pa on pa.id = '
               'r.id_procedimiento where r.id_pregunta = 66 and r.id_alternativa in (171, 172) and '
               "pa.tipo_procedimiento in ('PA', 'TR', 'PT') and pa.estado in ('Pendiente', 'Completado');",
      'descripcion': 'Número de registros que responden que realizan comunicaciones oficiales a través de una '
                     'plataforma electrónica',
      'fecha_creacion': datetime.datetime(2023, 8, 9, 8, 23, 23),
      'fecha_actualizacion': datetime.datetime(2023, 8, 9, 8, 23, 25),
      'orden': 6,
      'query_percent': ''},
     {'id': 12,
      'id_reporte': 3,
      'nombre': 'PA con plataformas electrónicas',
      'tipo': 'number',
      'visible': True,
      'query': 'select count(*) from cpat.respuestas r join cpat.procedimiento_administrativo pa on pa.id = '
               'r.id_procedimiento where r.id_pregunta = 28  and r.id_alternativa = 102 and '
               "pa.tipo_procedimiento in ('PA', 'TR', 'PT') and pa.estado in ('Pendiente', 'Completado')",
      'descripcion': 'Número de registros que responde la opción "Las plataformas electrónicas soportan todas '
                     'las etapas de tramitación del procedimiento administrativo y/o trámite"',
      'fecha_creacion': datetime.datetime(2023, 8, 9, 8, 26, 40),
      'fecha_actualizacion': datetime.datetime(2023, 8, 9, 8, 26, 41),
      'orden': 3,
      'query_percent': ''},
     {'id': 13,
      'id_reporte': 4,
      'nombre': 'Canal digital',
      'tipo': 'number',
      'visible': True,
      'query': 'select sum(t.cantidad) as "count" from cpat.transacciones t join '
               'cpat.procedimiento_administrativo pa on t.id_procedimiento = pa.id where t.canal = 1 and '
               "pa.tipo_procedimiento in ('PA', 'TR', 'PT') and pa.estado in ('Pendiente', 'Completado')",
      'descripcion': 'Suma total de las transacciones informadas por todos los procedimientos administrativos y '
                     'trámites en el canal digital del año en curso',
      'fecha_creacion': datetime.datetime(2023, 8, 9, 8, 29, 51),
      'fecha_actualizacion': datetime.datetime(2023, 8, 9, 8, 29, 53),
      'orden': 1,
      'query_percent': ''},
     {'id': 14,
      'id_reporte': 4,
      'nombre': 'Canal presencial',
      'tipo': 'number',
      'visible': True,
      'query': 'select sum(t.cantidad) as "count" from cpat.transacciones t join '
               'cpat.procedimiento_administrativo pa on t.id_procedimiento = pa.id where t.canal = 2 and '
               "pa.tipo_procedimiento in ('PA', 'TR', 'PT') and pa.estado in ('Pendiente', 'Completado')",
      'descripcion': 'Suma total de las transacciones informadas por todos los procedimientos administrativos y '
                     'trámites en el canal presencial del año en curso',
      'fecha_creacion': datetime.datetime(2023, 8, 9, 8, 31, 40),
      'fecha_actualizacion': datetime.datetime(2023, 8, 9, 8, 31, 41),
      'orden': 2,
      'query_percent': ''},
     {'id': 15,
      'id_reporte': 4,
      'nombre': 'Canal telefónico',
      'tipo': 'number',
      'visible': True,
      'query': 'select sum(t.cantidad) as "count" from cpat.transacciones t join '
               'cpat.procedimiento_administrativo pa on t.id_procedimiento = pa.id where t.canal = 3 and '
               "pa.tipo_procedimiento in ('PA', 'TR', 'PT') and pa.estado in ('Pendiente', 'Completado')",
      'descripcion': 'Suma total de las transacciones informadas por todos los procedimientos administrativos y '
                     'trámites en el canal telefónico del año en curso',
      'fecha_creacion': datetime.datetime(2023, 8, 9, 8, 33, 41),
      'fecha_actualizacion': datetime.datetime(2023, 8, 9, 8, 33, 43),
      'orden': 3,
      'query_percent': ''},
     {'id': 16,
      'id_reporte': 4,
      'nombre': 'Canal módulos de autenticación',
      'tipo': 'number',
      'visible': True,
      'query': 'select sum(t.cantidad) as "count" from cpat.transacciones t join '
               'cpat.procedimiento_administrativo pa on t.id_procedimiento = pa.id where t.canal = 4 and '
               "pa.tipo_procedimiento in ('PA', 'TR', 'PT') and pa.estado in ('Pendiente', 'Completado')",
      'descripcion': 'Suma total de las transacciones informadas por todos los procedimientos administrativos y '
                     'trámites en el canal módulo de autoatención del año en curso',
      'fecha_creacion': datetime.datetime(2023, 8, 9, 8, 35, 13),
      'fecha_actualizacion': datetime.datetime(2023, 8, 9, 8, 35, 14),
      'orden': 4,
      'query_percent': ''},
     {'id': 17,
      'id_reporte': 4,
      'nombre': 'Total de transacciones',
      'tipo': 'number',
      'visible': True,
      'query': 'select sum(t.cantidad) as "count" from cpat.transacciones t join '
               'cpat.procedimiento_administrativo pa on t.id_procedimiento = pa.id where pa.tipo_procedimiento '
               "in ('PA', 'TR', 'PT') and pa.estado in ('Pendiente', 'Completado')",
      'descripcion': 'Suma de todos los canales para todos los registros de una misma institución',
      'fecha_creacion': datetime.datetime(2023, 8, 9, 8, 37, 24),
      'fecha_actualizacion': datetime.datetime(2023, 8, 9, 8, 37, 26),
      'orden': 5,
      'query_percent': ''},
     {'id': 18,
      'id_reporte': 2,
      'nombre': 'Procedimientos administrativos digitales',
      'tipo': 'percentage',
      'visible': True,
      'query': 'select count(*) from cpat.indicador_proc_adm_digitales pa where pa.id_institucion is not null',
      'descripcion': DESCRIPCION_PENDIENTE,
      'fecha_creacion': datetime.datetime(2023, 9, 5, 17, 30, 27),
      'fecha_actualizacion': datetime.datetime(2023, 9, 5, 17, 30, 29),
      'orden': 1,
      'query_percent': 'select count(*) as percent from cpat.procedimiento_administrativo pa where '
                       "pa.tipo_procedimiento in ('PA', 'PT') and pa.estado in ('Pendiente', 'Completado') and "
                       'pa.id_institucion = any(%s)'},
     {'id': 19,
      'id_reporte': 2,
      'nombre': 'Trámites digitales',
      'tipo': 'percentage',
      'visible': True,
      'query': 'select count(*) from cpat.procedimiento_administrativo pa join cpat.respuestas r on pa.id = '
               "r.id_procedimiento where pa.tipo_procedimiento = 'TR' and (r.id_pregunta = 23 and "
               "r.id_alternativa = 88) and (pa.tipo_procedimiento = 'TR' and pa.estado in ('Pendiente', "
               "'Completado'))",
      'descripcion': DESCRIPCION_PENDIENTE,
      'fecha_creacion': datetime.datetime(2023, 9, 5, 17, 32, 41),
      'fecha_actualizacion': datetime.datetime(2023, 9, 5, 17, 32, 42),
      'orden': 2,
      'query_percent': 'select count(*) as percent from cpat.procedimiento_administrativo pa where '
                       "pa.tipo_procedimiento in ('TR') and pa.estado in ('Pendiente', 'Completado') and "
                       'pa.id_institucion = any(%s)'},
     {'id': 20,
      'id_reporte': 2,
      'nombre': 'Total de registros digitales',
      'tipo': 'percentage',
      'visible': True,
      'query': 'select count(*) from cpat.tramites_totales pa where pa.id is not null ',
      'descripcion': 'Suma de los totales anteriores: Procedimientos administrativos digitales y trámites '
                     'digitales.',
      'fecha_creacion': datetime.datetime(2023, 10, 4, 12, 4, 8),
      'fecha_actualizacion': datetime.datetime(2023, 10, 4, 12, 4, 10),
      'orden': 3,
      'query_percent': 'select count(*) as percent from cpat.procedimiento_administrativo pa where pa.estado in '
                       "('Pendiente', 'Completado') and pa.id_institucion = any(%s)"},
     {'id': 21,
      'id_reporte': 5,
      'nombre': 'Procedimientos administrativos vigentes',
      'tipo': 'number',
      'visible': True,
      'query': 'select sum(sq.total) as count from (\n'
               '    select pa.tipo_procedimiento, count(*) as total from cpat.procedimiento_administrativo pa\n'
               "    where pa.tipo_procedimiento in ('PA', 'PT')\n"
               '    group by pa.tipo_procedimiento\n'
               ') as sq',
      'descripcion': 'Número de registros ingresado por un OAE en el módulo de Registro, solamente (PA y PT). '
                     'Estos corresponde a estado Completo o pendiente por completar, los borrados o eliminados '
                     'no deben ser considerados.',
      'fecha_creacion': datetime.datetime(2023, 9, 13, 22, 3, 54),
      'fecha_actualizacion': datetime.datetime(2023, 9, 13, 22, 3, 56),
      'orden': 1,
      'query_percent': ''},
     {'id': 22,
      'id_reporte': 5,
      'nombre': 'Procedimientos administrativos digitales',
      'tipo': 'number',
      'visible': True,
      'query': 'select count(*) from cpat.proc_tramites_digitales pa where pa.id_institucion is not null',
      'descripcion': DESCRIPCION_PENDIENTE,
      'fecha_creacion': datetime.datetime(2023, 9, 13, 22, 22, 32),
      'fecha_actualizacion': datetime.datetime(2023, 9, 13, 22, 22, 33),
      'orden': 2,
      'query_percent': ''},
     {'id': 23,
      'id_reporte': 13,
      'nombre': 'PA con claveúnica',
      'tipo': 'number',
      'visible': True,
      'query': 'select count(*) from cpat.procedimiento_administrativo pa join cpat.respuestas r on pa.id = '
               "r.id_procedimiento where pa.tipo_procedimiento = 'PA' and pa.estado in ('Pendiente', "
               "'Completado') and r.id_alternativa = 117",
      'descripcion': 'Número de registros que responden la opción "claveúnica" en la pregunta Indique mecanismo '
                     'de autenticación digital',
      'fecha_creacion': datetime.datetime(2023, 9, 13, 22, 29, 46),
      'fecha_actualizacion': datetime.datetime(2023, 9, 13, 22, 29, 49),
      'orden': 2,
      'query_percent': ''},
     {'id': 24,
      'id_reporte': 13,
      'nombre': 'PA con plataformas electrónicas',
      'tipo': 'number',
      'visible': True,
      'query': 'select count(*) from cpat.respuestas r join cpat.procedimiento_administrativo pa on pa.id = '
               'r.id_procedimiento where r.id_pregunta = 28 and r.id_alternativa = 103 and pa.tipo_procedimiento '
               "= 'PA' and pa.estado in ('Pendiente', 'Completado');",
      'descripcion': 'Número de registros que responde la opción "Las plataformas electrónicas soportan todas '
                     'las etapas de tramitación del procedimiento administrativo y/o trámite"',
      'fecha_creacion': datetime.datetime(2023, 9, 13, 22, 30, 2),
      'fecha_actualizacion': datetime.datetime(2023, 9, 13, 22, 30, 3),
      'orden': 1,
      'query_percent': ''},
     {'id': 25,
      'id_reporte': 13,
      'nombre': 'PA que interoperan',
      'tipo': 'number',
      'visible': True,
      'query': 'select count(*) from cpat.procedimiento_administrativo pa join cpat.respuestas r on '
               "r.id_procedimiento = pa.id where (r.id_alternativa = 213) and (pa.tipo_procedimiento = 'PA' and "
               "pa.estado in ('Pendiente', 'Completado'))",
      'descripcion': 'Número de registros que responden que interoperan a través de PISEE en la pregunta "¿Qué '
                     'medio utiliza para interoperar electrónicamente?',
      'fecha_creacion': datetime.datetime(2023, 9, 13, 22, 31, 10),
      'fecha_actualizacion': datetime.datetime(2023, 9, 13, 22, 31, 10),
      'orden': 3,
      'query_percent': ''},
     {'id': 26,
      'id_reporte': 13,
      'nombre': 'PA que envían notificaciones electrónicas',
      'tipo': 'number',
      'visible': True,
      'query': 'select count(sq.id_procedimiento) from (\n'
               '    select r.id_procedimiento, count(*)\n'
               '    from cpat.procedimiento_administrativo pa\n'
               '    left join cpat.respuestas r on pa.id = r.id_procedimiento\n'
               "    where (r.id_alternativa in (132, 133, 203, 205, 204, 206)) and (pa.tipo_procedimiento = 'PA' "
               "and pa.estado in ('Pendiente', 'Completado'))\n"
               '    group by r.id_procedimiento\n'
               ') as sq where sq.count = 3',
      'descripcion': DESCRIPCION_PENDIENTE,
      'fecha_creacion': datetime.datetime(2023, 9, 13, 22, 32, 36),
      'fecha_actualizacion': datetime.datetime(2023, 9, 13, 22, 32, 38),
      'orden': 4,
      'query_percent': ''},
     {'id': 27,
      'id_reporte': 14,
      'nombre': 'Estado de instituciones en período',
      'tipo': 'percentage',
      'visible': True,
      'query': '',
      'descripcion': '',
      'fecha_creacion': datetime.datetime(2023, 10, 11, 14, 55, 4),
      'fecha_actualizacion': datetime.datetime(2023, 10, 11, 14, 55, 5),
      'orden': 1,
      'query_percent': ''},
     {'id': 28,
      'id_reporte': 14,
      'nombre': 'Digitalización de Procedimientos Administrativos y Trámites',
      'tipo': 'percentage',
      'visible': True,
      'query': 'select count(sq.id_procedimiento) from (\n'
               '        select r.id_procedimiento, count(*)\n'
               '        from cpat.procedimiento_administrativo pa\n'
               '        left join cpat.respuestas r on pa.id = r.id_procedimiento\n'
               "        where (r.id_alternativa in (87, 88)) and (pa.tipo_procedimiento in ('PA', 'PT', 'TR') "
               "and pa.estado in ('Pendiente', 'Completado'))\n"
               '        group by r.id_procedimiento\n'
               '        ) as sq where sq.count >= 1',
      'descripcion': DESCRIPCION_PENDIENTE,
      'fecha_creacion': datetime.datetime(2023, 10, 11, 14, 56, 50),
      'fecha_actualizacion': datetime.datetime(2023, 10, 11, 14, 56, 52),
      'orden': 2,
      'query_percent': ''}]
)

# En orden de creación: tramites_totales usa proc_tramites_digitales
VISTAS_INDICADORES = {
    "proc_tramites_digitales": r"""
CREATE VIEW cpat.proc_tramites_digitales AS
(
         SELECT pa.id_institucion,
            pa.id
           FROM cpat.respuestas r
             JOIN cpat.procedimiento_administrativo pa ON pa.id = r.id_procedimiento
          WHERE r.id_alternativa = 88 AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text])) AND pa.tipo_procedimiento::text = 'PT'::text
        INTERSECT
         SELECT pa.id_institucion,
            pa.id
           FROM cpat.respuestas r
             JOIN cpat.procedimiento_administrativo pa ON pa.id = r.id_procedimiento
          WHERE (r.id_alternativa = ANY (ARRAY[117, 118])) AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text])) AND pa.tipo_procedimiento::text = 'PT'::text
        INTERSECT
         SELECT pa.id_institucion,
            pa.id
           FROM cpat.respuestas r
             JOIN cpat.procedimiento_administrativo pa ON pa.id = r.id_procedimiento
          WHERE r.id_alternativa = 142 AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text])) AND pa.tipo_procedimiento::text = 'PT'::text
) UNION (
         SELECT pa.id_institucion,
            pa.id
           FROM cpat.respuestas r
             JOIN cpat.procedimiento_administrativo pa ON pa.id = r.id_procedimiento
          WHERE r.id_alternativa = 140 AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text])) AND pa.tipo_procedimiento::text = 'PT'::text
        INTERSECT
         SELECT pa.id_institucion,
            pa.id
           FROM cpat.respuestas r
             JOIN cpat.procedimiento_administrativo pa ON pa.id = r.id_procedimiento
          WHERE r.id_alternativa = 145 AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text])) AND pa.tipo_procedimiento::text = 'PT'::text
        INTERSECT
         SELECT pa.id_institucion,
            pa.id
           FROM cpat.respuestas r
             JOIN cpat.procedimiento_administrativo pa ON pa.id = r.id_procedimiento
          WHERE r.id_alternativa = 213 AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text])) AND pa.tipo_procedimiento::text = 'PT'::text
        INTERSECT
         SELECT pa.id_institucion,
            pa.id
           FROM cpat.respuestas r
             JOIN cpat.procedimiento_administrativo pa ON pa.id = r.id_procedimiento
          WHERE (r.id_alternativa = ANY (ARRAY[103, 104])) AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text])) AND pa.tipo_procedimiento::text = 'PT'::text
        INTERSECT
         SELECT pa.id_institucion,
            pa.id
           FROM cpat.respuestas r
             JOIN cpat.procedimiento_administrativo pa ON pa.id = r.id_procedimiento
          WHERE r.id_alternativa = 181 AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text])) AND pa.tipo_procedimiento::text = 'PT'::text
        INTERSECT
         SELECT pa.id_institucion,
            pa.id
           FROM cpat.respuestas r
             JOIN cpat.procedimiento_administrativo pa ON pa.id = r.id_procedimiento
          WHERE (r.id_alternativa = ANY (ARRAY[246, 248])) AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text])) AND pa.tipo_procedimiento::text = 'PT'::text
        INTERSECT
         SELECT pa.id_institucion,
            pa.id
           FROM cpat.respuestas r
             JOIN cpat.procedimiento_administrativo pa ON pa.id = r.id_procedimiento
          WHERE r.id_alternativa = 127 AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text])) AND pa.tipo_procedimiento::text = 'PT'::text
)
UNION (
         SELECT pa.id_institucion,
            pa.id
           FROM cpat.respuestas r
             JOIN cpat.procedimiento_administrativo pa ON pa.id = r.id_procedimiento
          WHERE r.id_alternativa = 126 AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text])) AND pa.tipo_procedimiento::text = 'PT'::text
        INTERSECT
         SELECT a.id_institucion,
            a.id_procedimiento AS id
           FROM ( SELECT pa.id_institucion,
                    r.id_procedimiento,
                        CASE
                            WHEN count(*) = ANY (ARRAY[0::bigint, 2::bigint]) THEN true
                            WHEN count(*) = 1 THEN false
                            ELSE NULL::boolean
                        END AS res
                   FROM cpat.respuestas r
                     JOIN cpat.procedimiento_administrativo pa ON pa.id = r.id_procedimiento
                  WHERE (r.id_alternativa = ANY (ARRAY[132, 133])) AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text])) AND pa.tipo_procedimiento::text = 'PT'::text
                  GROUP BY r.id_procedimiento, pa.id_institucion
                UNION
                 SELECT pa.id_institucion,
                    r.id_procedimiento,
                        CASE
                            WHEN count(*) = ANY (ARRAY[0::bigint, 2::bigint]) THEN true
                            WHEN count(*) = 1 THEN false
                            ELSE NULL::boolean
                        END AS res
                   FROM cpat.respuestas r
                     JOIN cpat.procedimiento_administrativo pa ON pa.id = r.id_procedimiento
                  WHERE (r.id_alternativa = ANY (ARRAY[203, 205])) AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text])) AND pa.tipo_procedimiento::text = 'PT'::text
                  GROUP BY r.id_procedimiento, pa.id_institucion
                UNION
                 SELECT pa.id_institucion,
                    r.id_procedimiento,
                        CASE
                            WHEN count(*) = ANY (ARRAY[0::bigint, 2::bigint]) THEN true
                            WHEN count(*) = 1 THEN false
                            ELSE NULL::boolean
                        END AS res
                   FROM cpat.respuestas r
                     JOIN cpat.procedimiento_administrativo pa ON pa.id = r.id_procedimiento
                  WHERE (r.id_alternativa = ANY (ARRAY[206, 204])) AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text])) AND pa.tipo_procedimiento::text = 'PT'::text
                  GROUP BY r.id_procedimiento, pa.id_institucion) a
          GROUP BY a.id_procedimiento, a.id_institucion
         HAVING bool_and(a.res)
)
""",
    "tramites_totales": r"""
CREATE VIEW cpat.tramites_totales AS
SELECT p.id_institucion,
    p.id
   FROM cpat.proc_tramites_digitales p
UNION
 SELECT pa.id_institucion,
    pa.id
   FROM cpat.procedimiento_administrativo pa
     JOIN cpat.respuestas r ON pa.id = r.id_procedimiento
  WHERE pa.tipo_procedimiento::text = 'TR'::text AND r.id_pregunta = 23 AND r.id_alternativa = 88 AND pa.tipo_procedimiento::text = 'TR'::text AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text]))
""",
    "indicador_proc_adm_digitales": r"""
CREATE VIEW cpat.indicador_proc_adm_digitales AS
(
         SELECT pa.id_institucion,
            pa.id
           FROM cpat.respuestas r
             JOIN cpat.procedimiento_administrativo pa ON pa.id = r.id_procedimiento
          WHERE r.id_alternativa = 88 AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text]))
        INTERSECT
         SELECT pa.id_institucion,
            pa.id
           FROM cpat.respuestas r
             JOIN cpat.procedimiento_administrativo pa ON pa.id = r.id_procedimiento
          WHERE r.id_alternativa = 181 AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text]))
        INTERSECT
         SELECT pa.id_institucion,
            pa.id
           FROM cpat.respuestas r
             JOIN cpat.procedimiento_administrativo pa ON pa.id = r.id_procedimiento
          WHERE (r.id_alternativa = ANY (ARRAY[117, 118])) AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text]))
        INTERSECT
         SELECT pa.id_institucion,
            pa.id
           FROM cpat.respuestas r
             JOIN cpat.procedimiento_administrativo pa ON pa.id = r.id_procedimiento
          WHERE r.id_alternativa = 142 AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text]))
) UNION (
         SELECT pa.id_institucion,
            pa.id
           FROM cpat.respuestas r
             JOIN cpat.procedimiento_administrativo pa ON pa.id = r.id_procedimiento
          WHERE r.id_alternativa = 140 AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text]))
        INTERSECT
         SELECT pa.id_institucion,
            pa.id
           FROM cpat.respuestas r
             JOIN cpat.procedimiento_administrativo pa ON pa.id = r.id_procedimiento
          WHERE r.id_alternativa = 145 AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text]))
        INTERSECT
         SELECT pa.id_institucion,
            pa.id
           FROM cpat.respuestas r
             JOIN cpat.procedimiento_administrativo pa ON pa.id = r.id_procedimiento
          WHERE r.id_alternativa = 213 AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text]))
        INTERSECT
         SELECT pa.id_institucion,
            pa.id
           FROM cpat.respuestas r
             JOIN cpat.procedimiento_administrativo pa ON pa.id = r.id_procedimiento
          WHERE (r.id_alternativa = ANY (ARRAY[246, 248])) AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text])) AND (pa.tipo_procedimiento::text = ANY (ARRAY['PT'::character varying::text, 'PA'::character varying::text]))
        INTERSECT
         SELECT pa.id_institucion,
            pa.id
           FROM cpat.respuestas r
             JOIN cpat.procedimiento_administrativo pa ON pa.id = r.id_procedimiento
          WHERE r.id_alternativa = 127 AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text])) AND (pa.tipo_procedimiento::text = ANY (ARRAY['PT'::character varying::text, 'PA'::character varying::text]))
)
UNION (
         SELECT pa.id_institucion,
            pa.id
           FROM cpat.respuestas r
             JOIN cpat.procedimiento_administrativo pa ON pa.id = r.id_procedimiento
          WHERE r.id_alternativa = 126 AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text])) AND (pa.tipo_procedimiento::text = ANY (ARRAY['PT'::character varying::text, 'PA'::character varying::text]))
        INTERSECT
         SELECT a.id_institucion,
            a.id_procedimiento AS id
           FROM ( SELECT pa.id_institucion,
                    r.id_procedimiento,
                        CASE
                            WHEN count(*) = ANY (ARRAY[0::bigint, 2::bigint]) THEN true
                            WHEN count(*) = 1 THEN false
                            ELSE NULL::boolean
                        END AS res
                   FROM cpat.respuestas r
                     JOIN cpat.procedimiento_administrativo pa ON pa.id = r.id_procedimiento
                  WHERE (r.id_alternativa = ANY (ARRAY[132, 133])) AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text])) AND (pa.tipo_procedimiento::text = ANY (ARRAY['PT'::character varying::text, 'PA'::character varying::text]))
                  GROUP BY r.id_procedimiento, pa.id_institucion
                UNION
                 SELECT pa.id_institucion,
                    r.id_procedimiento,
                        CASE
                            WHEN count(*) = ANY (ARRAY[0::bigint, 2::bigint]) THEN true
                            WHEN count(*) = 1 THEN false
                            ELSE NULL::boolean
                        END AS res
                   FROM cpat.respuestas r
                     JOIN cpat.procedimiento_administrativo pa ON pa.id = r.id_procedimiento
                  WHERE (r.id_alternativa = ANY (ARRAY[203, 205])) AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text])) AND (pa.tipo_procedimiento::text = ANY (ARRAY['PT'::character varying::text, 'PA'::character varying::text]))
                  GROUP BY r.id_procedimiento, pa.id_institucion
                UNION
                 SELECT pa.id_institucion,
                    r.id_procedimiento,
                        CASE
                            WHEN count(*) = ANY (ARRAY[0::bigint, 2::bigint]) THEN true
                            WHEN count(*) = 1 THEN false
                            ELSE NULL::boolean
                        END AS res
                   FROM cpat.respuestas r
                     JOIN cpat.procedimiento_administrativo pa ON pa.id = r.id_procedimiento
                  WHERE (r.id_alternativa = ANY (ARRAY[202, 204])) AND (pa.estado::text = ANY (ARRAY['Pendiente'::character varying::text, 'Completado'::character varying::text])) AND (pa.tipo_procedimiento::text = ANY (ARRAY['PT'::character varying::text, 'PA'::character varying::text]))
                  GROUP BY r.id_procedimiento, pa.id_institucion) a
          GROUP BY a.id_procedimiento, a.id_institucion
         HAVING bool_and(a.res)
)
""",
}


def upgrade():
    for vista in VISTAS_A_ELIMINAR:
        op.execute(f"DROP VIEW IF EXISTS cpat.{vista}")
    op.execute("DROP TABLE IF EXISTS cpat.indicadores")


def downgrade():
    op.execute(TABLA_INDICADORES)
    tabla = sa.table(
        "indicadores",
        sa.column("id", sa.Integer),
        sa.column("id_reporte", sa.Integer),
        sa.column("nombre", sa.String),
        sa.column("tipo", sa.String),
        sa.column("visible", sa.Boolean),
        sa.column("query", sa.Text),
        sa.column("descripcion", sa.String),
        sa.column("fecha_creacion", sa.DateTime),
        sa.column("fecha_actualizacion", sa.DateTime),
        sa.column("orden", sa.Integer),
        sa.column("query_percent", sa.Text),
        schema="cpat",
    )
    # bulk_insert usa parámetros: el SQL guardado en query no se interpreta
    op.bulk_insert(tabla, list(FILAS_INDICADORES))
    for sentencia in SECUENCIA_INDICADORES:
        op.execute(sentencia)
    for definicion in VISTAS_INDICADORES.values():
        op.execute(definicion)

"""0112 Carga de sql para indicadores

Revision ID: 76e003ab2247
Revises: 94381280846f
Create Date: 2023-10-30 22:57:34.988077

"""

from alembic import op
import sqlalchemy as sa
from utils import upsert_from

# revision identifiers, used by Alembic.
revision = "76e003ab2247"
down_revision = "94381280846f"
branch_labels = None
depends_on = None


def upgrade() -> None:

    op.execute(
        "INSERT INTO cpat.reportes (nombre,fecha_creacion,fecha_actualizacion,descripcion,documento,acronimo,solo_admin,filtros,formatos,vista,orden) VALUES('Consolidado indicador de transformación digital','2023-08-24 09:51:55','2023-08-24 09:51:57','Descripción pendiente',true,'DTI',false,NULL,'[\"xlsx\"]',NULL,NULL)"
    )
    op.execute(
        "INSERT INTO cpat.reportes (nombre,fecha_creacion,fecha_actualizacion,descripcion,documento,acronimo,solo_admin,filtros,formatos,vista,orden) VALUES('Consolidado de transacciones','2023-08-24 09:49:54','2023-08-24 09:49:56','Contiene el detalle de lo informado por la institución en el módulo transacciones, desagregado por canal de atención y mes.',true,'CT',false,NULL,'[\"csv\", \"xlsx\"]',NULL,NULL)"
    )
    op.execute(
        "INSERT INTO cpat.reportes (nombre,fecha_creacion,fecha_actualizacion,descripcion,documento,acronimo,solo_admin,filtros,formatos,vista,orden) VALUES('Nómina','2023-08-03 15:07:49','2023-08-03 15:07:52',NULL,false,NULL,NULL,NULL,NULL,'general',1)"
    )
    op.execute(
        "INSERT INTO cpat.reportes (nombre,fecha_creacion,fecha_actualizacion,descripcion,documento,acronimo,solo_admin,filtros,formatos,vista,orden) VALUES('Consolidado de procedimientos administrativos y trámites','2023-08-24 09:51:00','2023-08-24 09:51:01','Contiene el detalle de lo informado por la institución en el módulo registro.',true,'CAPF',false,NULL,'[\"csv\", \"xlsx\"]',NULL,NULL)"
    )
    op.execute(
        "INSERT INTO cpat.reportes (nombre,fecha_creacion,fecha_actualizacion,descripcion,documento,acronimo,solo_admin,filtros,formatos,vista,orden) VALUES('Caracterización','2023-08-03 15:09:16','2023-08-03 15:09:18',NULL,false,NULL,NULL,NULL,NULL,'general',3)"
    )
    op.execute(
        "INSERT INTO cpat.reportes (nombre,fecha_creacion,fecha_actualizacion,descripcion,documento,acronimo,solo_admin,filtros,formatos,vista,orden) VALUES('Transacciones','2023-08-03 15:10:01','2023-08-03 15:10:03',NULL,false,NULL,NULL,NULL,NULL,'general',4)"
    )
    op.execute(
        "INSERT INTO cpat.reportes (nombre,fecha_creacion,fecha_actualizacion,descripcion,documento,acronimo,solo_admin,filtros,formatos,vista,orden) VALUES('Digitalización','2023-08-03 15:08:25','2023-08-03 15:08:27',NULL,false,NULL,NULL,NULL,NULL,'general',2)"
    )
    op.execute(
        "INSERT INTO cpat.reportes (nombre,fecha_creacion,fecha_actualizacion,descripcion,documento,acronimo,solo_admin,filtros,formatos,vista,orden) VALUES('Consolidado de procedimientos administrativos y trámites','2023-08-18 09:33:11','2023-08-18 09:33:12','Contiene el detalle de lo informado por todas las instituciones que forman parte del CPAT, en el módulo registro.',true,'CAPF',true,'{\"Seleccione tipo de reporte\": {\"options\": [\"Municipios\",\"Nivel central\"], \"required\": true}}','[\"csv\", \"xlsx\"]',NULL,1)"
    )
    op.execute(
        'INSERT INTO cpat.reportes (nombre,fecha_creacion,fecha_actualizacion,descripcion,documento,acronimo,solo_admin,filtros,formatos,vista,orden) VALUES(\'Estado de avance\',\'2023-08-18 09:34:47\',\'2023-08-18 09:34:49\',\'Contiene para cada una de las instituciones que forman parte del CPAT información sobre sus períodos.\',true,\'PS\',true,\'{"Año": {"options": [], "required": true}, "Seleccione tipo de reporte": {"options": ["Municipios","Nivel central"], "required": false}}\',\'["csv", "xlsx"]\',NULL,3)'
    )
    op.execute(
        'INSERT INTO cpat.reportes (nombre,fecha_creacion,fecha_actualizacion,descripcion,documento,acronimo,solo_admin,filtros,formatos,vista,orden) VALUES(\'Consolidado de transacciones\',\'2023-08-18 09:33:51\',\'2023-08-18 09:33:53\',\'Contiene el detalle de lo informado por todas las instituciones que forman parte del CPAT, en el módulo transacciones, desagregado por canal de atención y mes.\',true,\'CT\',true,\'{"Año": {"options": [], "required": true}, "Seleccione tipo de reporte": {"options": ["Municipios","Nivel central"], "required": false}}\',\'["csv", "xlsx"]\',NULL,2)'
    )
    op.execute(
        "INSERT INTO cpat.reportes (nombre,fecha_creacion,fecha_actualizacion,descripcion,documento,acronimo,solo_admin,filtros,formatos,vista,orden) VALUES('Consolidado indicador de transformación digital','2023-09-15 15:04:39','2023-09-15 15:04:40','Descripción pendiente',true,'CDTI',true,NULL,'[\"zip\"]',NULL,4)"
    )
    op.execute(
        "INSERT INTO cpat.reportes (nombre,fecha_creacion,fecha_actualizacion,descripcion,documento,acronimo,solo_admin,filtros,formatos,vista,orden) VALUES('Resumen de instituciones','2023-10-05 15:46:33','2023-10-05 15:46:34',NULL,false,NULL,NULL,NULL,NULL,'institutions',1)"
    )
    op.execute(
        "INSERT INTO cpat.reportes (nombre,fecha_creacion,fecha_actualizacion,descripcion,documento,acronimo,solo_admin,filtros,formatos,vista,orden) VALUES('Fórmula de cálculo ITD','2023-08-09 08:07:12','2023-08-09 08:07:14',NULL,false,NULL,NULL,NULL,NULL,'indicator',1)"
    )
    op.execute(
        "INSERT INTO cpat.reportes (nombre,fecha_creacion,fecha_actualizacion,descripcion,documento,acronimo,solo_admin,filtros,formatos,vista,orden) VALUES('Caracterización','2023-09-13 22:25:25','2023-09-13 22:25:26',NULL,false,NULL,NULL,NULL,NULL,'indicator',2)"
    )

    upsert_from("sql_scripts/data/update_20231026/indicadores.csv", "indicadores", "cpat", "id")


def downgrade() -> None:
    pass

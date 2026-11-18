"""0146_agrega llave_api y descripcion_api a preguntas

Revision ID: 7cdc9d424b6e
Revises: 9611c2f091be
Create Date: 2026-11-17 16:26:17.586756

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '7cdc9d424b6e'
down_revision = '9611c2f091be'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "preguntas",
        sa.Column("llave_api", sa.String(60), nullable=True, server_default=None),
        schema="cpat",
    )
    op.add_column(
        "preguntas",
        sa.Column("descripcion_api", sa.Text(), nullable=True, server_default=None),
        schema="cpat",
    )
    op.execute(
        """
        UPDATE cpat.preguntas AS p
        SET llave_api = v.llave_api
        FROM (VALUES
            (4, 'area_responsable'),
            (5, 'cargo_responsable'),
            (6, 'tipo_inicio'),
            (8, 'producto'),
            (9, 'numero_ley'),
            (10, 'url_ley'),
            (11, 'otras_fuentes'),
            (12, 'tipo_fuente_normativa'),
            (13, 'nombre_fuente_normativa'),
            (15, 'pago_asociado'),
            (16, 'tipo_moneda'),
            (17, 'monto'),
            (18, 'tipo_usuario'),
            (19, 'segmento_usuarios'),
            (23, 'nivel_digitalizacion'),
            (24, 'fecha_digitalizacion'),
            (27, 'canales_transaccionales'),
            (28, 'tipo_expediente'),
            (29, 'acceso_expediente'),
            (30, 'numero_plataformas_electronicas'),
            (32, 'alcance_plataformas_electronicas'),
            (33, 'autenticacion'),
            (34, 'firma_electronica'),
            (35, 'notificaciones'),
            (42, 'documentos_requeridos'),
            (43, 'medio_obtencion'),
            (59, 'documento_notarial'),
            (60, 'documento_notarial_nombre'),
            (62, 'url_inicio'),
            (63, 'ficha_chileatiende'),
            (65, 'url_fuente_normativa'),
            (68, 'acto_inicio'),
            (69, 'acto_termino'),
            (72, 'url_ficha_chileatiende'),
            (84, 'institucion_provee_solicitado_usuario'),
            (85, 'documento_solicitado_usuario'),
            (86, 'nombre_documento_solicitado_usuario'),
            (87, 'institucion_provee_intercambio_manual'),
            (88, 'tipo_informacion_intercambio_manual'),
            (89, 'documento_intercambio_manual'),
            (90, 'nombre_documento_intercambio_manual'),
            (91, 'medio_interoperabilidad'),
            (92, 'nombre_dato_intercambio_manual'),
            (93, 'institucion_provee_rie'),
            (94, 'institucion_interopera'),
            (95, 'servicio_web_rie'),
            (97, 'nombre_servicio_web_rie'),
            (99, 'nombre_dato_interopera'),
            (100, 'plataformas_digitalizacion'),
            (101, 'medio_comunicaciones_oficiales_oae'),
            (105, 'disponibilidad'),
            (106, 'autenticacion_funcionarios'),
            (107, 'inicio_solicitud'),
            (110, 'expediente_electronico')
        ) AS v(id_pregunta, llave_api)
        WHERE p.id_pregunta = v.id_pregunta
        """
    )


def downgrade():
    op.drop_column("preguntas", "descripcion_api", schema="cpat")
    op.drop_column("preguntas", "llave_api", schema="cpat")

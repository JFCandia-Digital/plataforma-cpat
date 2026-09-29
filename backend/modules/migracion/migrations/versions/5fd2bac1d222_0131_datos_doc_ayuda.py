"""0131 datos_doc_ayuda

Revision ID: 5fd2bac1d222
Revises: 320f37b1c20a
Create Date: 2023-12-04 16:58:32.680042

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '5fd2bac1d222'
down_revision = '320f37b1c20a'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        INSERT INTO cpat.doc_ayuda ("id", "updated_by","last_update", "is_active", "section", "module", "title", "content") 
        VALUES (
            16,
            44444444,
            current_timestamp,
            True,
            'Tipo Registro', 
            'Registro', 
            '', 
            '[{"id": 1, "nombre": "Procedimiento administrativo derivado de una función común", "descripcion": "Asociado a funciones comunes o transversales a la gestión pública, en áreas de soporte o apoyo al mandato institucional, que se desprenden de las áreas de gestión de personas, abastecimiento y/o compras públicas, auditoría, bienes y servicios, entre otras."},{"id": 2, "nombre": "Procedimiento administrativo derivado de una función específica", "descripcion": "Asociado a funciones específicas de los órganos de la administración del Estado, derivadas del cumplimiento del mandato institucional propio de cada uno de ellos. Este subconjunto de procedimientos administrativos abarca aquello que es más representativo del quehacer de la institución de cara a sus usuarios"},{"id": 3, "nombre": "Otras tramitaciones", "descripcion": "Todas las acciones necesarias para que una persona, tanto natural y/o jurídica, obtenga un producto entregado por una institución pública (bienes y/o servicios), el cual se genera una respuesta final para quien lo solicita."}]'
        );
    """)

    op.execute("""
        INSERT INTO cpat.doc_ayuda ("id", "updated_by", "last_update","is_active", "section","module",title,"content") 
        VALUES(
            17,
            44444444,
            current_timestamp,
            True,
            'Paso a Paso',
            'Inicio',
            '¿Cómo trabajar en CPAT?',
            '[{"id": 1, "nombre": "Configurar equipo", "descripcion": "El coordinador/a debe crear a la autoridad institucional, editores y/o invitados para que se desplieguen las otras secciones de la plataforma CPAT", "ruta": "/team", "accion": "Crear equipo de trabajo"},{"id": 2, "nombre": "Registrar procedimientos administrativos y trámites", "descripcion": "El equipo de trabajo informa los procedimientos administrativos y trámites de la institución", "ruta": "/records", "accion": "Ir a registro"},{"id": 3, "nombre": "Ir a registro", "descripcion": "Sección disponible a partir de 2024, para informar las transacciones del período", "ruta": "", "accion": ""}]'
            );
    """)
    
    op.create_primary_key("doc_ayuda_pk", "doc_ayuda", ["id"], schema='cpat')

def downgrade() -> None:
    op.drop_constraint("doc_ayuda_pk", "doc_ayuda", type_='primary')

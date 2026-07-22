"""empty message

Revision ID: cf272be29877
Revises: d71df3741d9c
Create Date: 2025-12-30 10:33:12.958578

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.sql import text

# revision identifiers, used by Alembic.
revision = 'cf272be29877'
down_revision = 'd71df3741d9c'
branch_labels = None
depends_on = None


def upgrade():
    conn   = op.get_bind()
    result = conn.execute(text("""
        INSERT INTO report.reports (
            id,
            label,
            name,
            description,
            filters,
            "extension",
            "sequence",
            active,
            created_at,
            update_at
        )
        VALUES (
            gen_random_uuid(),
            :label,
            :name,
            :description,
            NULL,
            NULL,
            NULL,
            true,
            now(),
            now()
        )
        RETURNING id;
    """), {
        "label": "form-details",
        "name": "Reporte con detalles de formularios",
        "description": "Generación de reporte con los detalles asociados a los formularios por cada institución",
    })

    report_id = result.scalar()

    conn.execute(text("""
        INSERT INTO report.reports_profiles (
            id,
            report_id,
            role_id,
            law_id,
            active,
            created_at,
            update_at
        )
        VALUES (
            gen_random_uuid(),
            :report_id,
            :role_id,
            :law_id,
            true,
            now(),
            now()
        );
    """), {
        "report_id": report_id,
        "role_id": "29bcfbd0-bb4f-4641-aadf-4830b335f97d",
        "law_id": "dc5cd80e-5938-4f9c-9234-b6a41abe1cbd"
    })


def downgrade():
    conn = op.get_bind()

    conn.execute(text("""
        DELETE FROM report.reports_profiles
        WHERE report_id IN (
            SELECT id FROM report.reports WHERE label = 'form-details'
        );
    """))

    conn.execute(text("""
        DELETE FROM report.reports
        WHERE label = 'form-details';
    """))
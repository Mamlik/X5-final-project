"""Виды оборудования и их привязка к комнатам."""

from alembic import op

revision = "002"
down_revision = "001"


def upgrade():
    op.execute("""
        CREATE TABLE equipment (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            name varchar(80) UNIQUE NOT NULL
        )
    """)
    op.execute("""
        CREATE TABLE resource_equipment (
            resource_id bigint REFERENCES resources(id),
            equipment_id bigint REFERENCES equipment(id),
            PRIMARY KEY (resource_id, equipment_id)
        )
    """)
    op.create_index(
        "ix_equipment_rooms", "resource_equipment", ["equipment_id", "resource_id"]
    )


def downgrade():
    op.drop_table("resource_equipment")
    op.drop_table("equipment")

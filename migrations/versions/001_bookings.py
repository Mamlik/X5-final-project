"""Пользователи, комнаты и брони."""

import sqlalchemy as sa
from alembic import op
from argon2 import PasswordHasher

revision = "001"
down_revision = None


def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    op.execute("""
        CREATE TABLE users (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            username varchar(64) UNIQUE NOT NULL,
            password_hash text NOT NULL,
            role text NOT NULL CHECK (role IN ('employee', 'admin'))
        )
    """)
    op.execute("""
        CREATE TABLE resources (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            name varchar(120) NOT NULL,
            capacity smallint NOT NULL CHECK (capacity BETWEEN 1 AND 500),
            is_active boolean NOT NULL DEFAULT true,
            created_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("""
        CREATE TABLE bookings (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            user_id bigint NOT NULL REFERENCES users(id),
            resource_id bigint NOT NULL REFERENCES resources(id),
            starts_at timestamptz NOT NULL,
            ends_at timestamptz NOT NULL,
            status text NOT NULL DEFAULT 'pending'
                CHECK (status IN ('pending', 'confirmed', 'cancelled')),
            comment varchar(500),
            created_at timestamptz NOT NULL DEFAULT now(),
            calendar_data_stale boolean NOT NULL DEFAULT false,
            idempotency_key uuid NOT NULL,
            UNIQUE (user_id, idempotency_key),
            CHECK (ends_at - starts_at BETWEEN interval '15 minutes' AND interval '8 hours'),
            CONSTRAINT no_overlap EXCLUDE USING gist (
                resource_id WITH =, tstzrange(starts_at, ends_at, '[)') WITH &&
            ) WHERE (status IN ('pending', 'confirmed'))
        )
    """)
    op.create_index("ix_bookings_user_start", "bookings", ["user_id", "starts_at"])
    op.create_index("ix_bookings_user_created", "bookings", ["user_id", "created_at"])
    op.create_index(
        "ix_bookings_resource_start", "bookings", ["resource_id", "starts_at"]
    )
    op.create_index(
        "ix_pending_created",
        "bookings",
        ["created_at"],
        postgresql_where=sa.text("status = 'pending'"),
    )

    # Учебные аккаунты из условия задания.
    hasher = PasswordHasher()
    for name in ("alice", "bob", "admin"):
        op.get_bind().execute(
            sa.text(
                "INSERT INTO users (username, password_hash, role) VALUES (:name, :hash, :role)"
            ),
            {
                "name": name,
                "hash": hasher.hash(f"{name}-secret"),
                "role": "admin" if name == "admin" else "employee",
            },
        )


def downgrade():
    op.drop_table("bookings")
    op.drop_table("resources")
    op.drop_table("users")

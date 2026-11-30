"""011 — Índices compostos para performance (RNFO02)

Revision ID: 011
Revises: 010
Create Date: 2026-11-30
"""

from alembic import op

revision = "011"
down_revision = "010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "ix_reservas_usuario_status",
        "reservas",
        ["usuario_id", "status"],
        unique=False,
    )

    op.create_index(
        "ix_reservas_criado_em",
        "reservas",
        ["criado_em"],
        unique=False,
    )

    op.create_index(
        "ix_avaliacoes_hotel_id",
        "avaliacoes",
        ["hotel_id"],
        unique=False,
    )

    op.create_index(
        "ix_reservas_quarto_id",
        "reservas",
        ["quarto_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_reservas_quarto_id", table_name="reservas")
    op.drop_index("ix_avaliacoes_hotel_id", table_name="avaliacoes")
    op.drop_index("ix_reservas_criado_em", table_name="reservas")
    op.drop_index("ix_reservas_usuario_status", table_name="reservas")
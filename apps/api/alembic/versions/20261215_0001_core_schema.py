"""core schema: companies, ticker_history, sp500_membership, source_documents, events

Revision ID: 0001
Revises:
Create Date: 2026-12-15

Hand-reviewed. Portable between Postgres (production) and SQLite (fast local tests):
JSONB / BIGINT degrade to JSON / INTEGER on SQLite, and partial indexes carry both dialect clauses.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

BIGINT_PK = sa.BigInteger().with_variant(sa.Integer(), "sqlite")
JSONB = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")
TZ = sa.DateTime(timezone=True)


def _provenance() -> list[sa.Column[object]]:
    return [
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("retrieved_at", TZ, nullable=False),
    ]


def _partial_unique(name: str, table: str, column: str, where: str) -> None:
    op.create_index(
        name,
        table,
        [column],
        unique=True,
        postgresql_where=sa.text(where),
        sqlite_where=sa.text(where),
    )


def upgrade() -> None:
    op.create_table(
        "companies",
        sa.Column("cik", sa.BigInteger(), autoincrement=False, nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("sec_name", sa.String(255), nullable=True),
        sa.Column("sector", sa.String(64), nullable=True),
        sa.Column("industry", sa.String(128), nullable=True),
        sa.Column("current_ticker", sa.String(16), nullable=True),
        *_provenance(),
        sa.Column("created_at", TZ, server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", TZ, server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("cik", name=op.f("pk_companies")),
    )
    op.create_index(op.f("ix_companies_current_ticker"), "companies", ["current_ticker"])
    op.create_index(op.f("ix_companies_sector"), "companies", ["sector"])

    op.create_table(
        "source_documents",
        sa.Column("id", BIGINT_PK, nullable=False),
        sa.Column("kind", sa.String(64), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("content_type", sa.String(128), nullable=True),
        sa.Column("byte_size", sa.Integer(), nullable=True),
        sa.Column("retrieved_at", TZ, nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_source_documents")),
        sa.UniqueConstraint("url", "sha256", name=op.f("uq_source_documents_url_sha256")),
    )
    op.create_index(op.f("ix_source_documents_kind"), "source_documents", ["kind"])

    op.create_table(
        "ticker_history",
        sa.Column("id", BIGINT_PK, nullable=False),
        sa.Column("company_cik", sa.BigInteger(), nullable=False),
        sa.Column("ticker", sa.String(16), nullable=False),
        sa.Column("share_class", sa.String(8), nullable=True),
        sa.Column("valid_from", sa.Date(), nullable=False),
        sa.Column("valid_to", sa.Date(), nullable=True),
        *_provenance(),
        sa.CheckConstraint(
            "valid_to IS NULL OR valid_to >= valid_from", name=op.f("ck_ticker_history_valid_range")
        ),
        sa.ForeignKeyConstraint(
            ["company_cik"], ["companies.cik"], name=op.f("fk_ticker_history_company_cik_companies")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ticker_history")),
    )
    op.create_index(op.f("ix_ticker_history_company_cik"), "ticker_history", ["company_cik"])
    _partial_unique("uq_ticker_history_open_ticker", "ticker_history", "ticker", "valid_to IS NULL")

    op.create_table(
        "sp500_membership",
        sa.Column("id", BIGINT_PK, nullable=False),
        sa.Column("company_cik", sa.BigInteger(), nullable=False),
        sa.Column("ticker", sa.String(16), nullable=False),
        sa.Column("added_date", sa.Date(), nullable=True),
        sa.Column("removed_date", sa.Date(), nullable=True),
        *_provenance(),
        sa.CheckConstraint(
            "removed_date IS NULL OR added_date IS NULL OR removed_date >= added_date",
            name=op.f("ck_sp500_membership_valid_range"),
        ),
        sa.ForeignKeyConstraint(
            ["company_cik"],
            ["companies.cik"],
            name=op.f("fk_sp500_membership_company_cik_companies"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sp500_membership")),
    )
    op.create_index(op.f("ix_sp500_membership_company_cik"), "sp500_membership", ["company_cik"])
    _partial_unique(
        "uq_sp500_membership_open_ticker", "sp500_membership", "ticker", "removed_date IS NULL"
    )

    op.create_table(
        "events",
        sa.Column("id", BIGINT_PK, nullable=False),
        sa.Column("company_cik", sa.BigInteger(), nullable=False),
        sa.Column("type", sa.String(64), nullable=False),
        sa.Column("external_id", sa.String(128), nullable=False),
        sa.Column("event_date", sa.Date(), nullable=False),
        sa.Column("transaction_date", sa.Date(), nullable=True),
        sa.Column("disclosure_date", sa.Date(), nullable=False),
        sa.Column("source_document_id", BIGINT_PK, nullable=False),
        sa.Column("supersedes_id", BIGINT_PK, nullable=True),
        sa.Column("payload", JSONB, nullable=False),
        *_provenance(),
        sa.CheckConstraint(
            "supersedes_id IS NULL OR supersedes_id <> id",
            name=op.f("ck_events_not_self_superseding"),
        ),
        sa.ForeignKeyConstraint(
            ["company_cik"], ["companies.cik"], name=op.f("fk_events_company_cik_companies")
        ),
        sa.ForeignKeyConstraint(
            ["source_document_id"],
            ["source_documents.id"],
            name=op.f("fk_events_source_document_id_source_documents"),
        ),
        sa.ForeignKeyConstraint(
            ["supersedes_id"], ["events.id"], name=op.f("fk_events_supersedes_id_events")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_events")),
        sa.UniqueConstraint("supersedes_id", name=op.f("uq_events_supersedes_id")),
        sa.UniqueConstraint("type", "external_id", name=op.f("uq_events_type_external_id")),
    )
    op.create_index(
        "ix_events_company_cik_disclosure_date", "events", ["company_cik", "disclosure_date"]
    )
    op.create_index("ix_events_company_cik_event_date", "events", ["company_cik", "event_date"])
    op.create_index(op.f("ix_events_source_document_id"), "events", ["source_document_id"])
    op.create_index(op.f("ix_events_type"), "events", ["type"])


def downgrade() -> None:
    # Dropping a table drops its indexes and constraints; children first.
    for table in ("events", "sp500_membership", "ticker_history", "source_documents", "companies"):
        op.drop_table(table)

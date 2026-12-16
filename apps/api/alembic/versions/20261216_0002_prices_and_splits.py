"""daily_prices and stock_splits

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-16
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

BIGINT_PK = sa.BigInteger().with_variant(sa.Integer(), "sqlite")
TZ = sa.DateTime(timezone=True)
PRICE = sa.Numeric(14, 4)


def upgrade() -> None:
    op.create_table(
        "daily_prices",
        sa.Column("ticker", sa.String(16), nullable=False),
        sa.Column("trade_date", sa.Date(), nullable=False),
        sa.Column("company_cik", sa.BigInteger(), nullable=False),
        sa.Column("open", PRICE, nullable=False),
        sa.Column("high", PRICE, nullable=False),
        sa.Column("low", PRICE, nullable=False),
        sa.Column("close", PRICE, nullable=False),
        sa.Column("volume", sa.BigInteger(), nullable=False),
        sa.Column("vwap", PRICE, nullable=True),
        sa.Column("transactions", sa.Integer(), nullable=True),
        sa.Column("source_document_id", BIGINT_PK, nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("retrieved_at", TZ, nullable=False),
        sa.ForeignKeyConstraint(
            ["company_cik"], ["companies.cik"], name=op.f("fk_daily_prices_company_cik_companies")
        ),
        sa.ForeignKeyConstraint(
            ["source_document_id"],
            ["source_documents.id"],
            name=op.f("fk_daily_prices_source_document_id_source_documents"),
        ),
        sa.PrimaryKeyConstraint("ticker", "trade_date", name=op.f("pk_daily_prices")),
    )
    op.create_index(
        "ix_daily_prices_company_cik_trade_date", "daily_prices", ["company_cik", "trade_date"]
    )
    op.create_index("ix_daily_prices_trade_date", "daily_prices", ["trade_date"])

    op.create_table(
        "stock_splits",
        sa.Column("id", BIGINT_PK, nullable=False),
        sa.Column("ticker", sa.String(16), nullable=False),
        sa.Column("execution_date", sa.Date(), nullable=False),
        sa.Column("split_from", sa.Numeric(18, 8), nullable=False),
        sa.Column("split_to", sa.Numeric(18, 8), nullable=False),
        sa.Column("adjustment_type", sa.String(32), nullable=True),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("retrieved_at", TZ, nullable=False),
        sa.CheckConstraint(
            "split_from > 0 AND split_to > 0", name=op.f("ck_stock_splits_positive_ratio")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_stock_splits")),
        sa.UniqueConstraint(
            "ticker", "execution_date", name=op.f("uq_stock_splits_ticker_execution_date")
        ),
    )


def downgrade() -> None:
    op.drop_table("stock_splits")
    op.drop_table("daily_prices")

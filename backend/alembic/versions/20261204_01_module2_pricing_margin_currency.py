"""Module 2: Pricing records, margin policies, user currency preference, and quotation financial snapshots.

Revision ID: 20261204_01
Revises:
Create Date: 2026-12-04 07:10:00
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "20261204_01"
down_revision = None
branch_labels = None
depends_on = None


def _table_exists(inspector, table_name: str) -> bool:
    return table_name in inspector.get_table_names()


def _column_exists(inspector, table_name: str, column_name: str) -> bool:
    return any(col["name"] == column_name for col in inspector.get_columns(table_name))


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)

    # 1. Users: preferred_currency
    if _table_exists(inspector, "users") and not _column_exists(inspector, "users", "preferred_currency"):
        op.add_column("users", sa.Column("preferred_currency", sa.String(length=8), nullable=False, server_default="USD"))

    # 2. Pricing records table
    if not _table_exists(inspector, "pricing_records"):
        op.create_table(
            "pricing_records",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("pricing_id", sa.String(length=32), nullable=False, unique=True),
            sa.Column("route_id", sa.String(length=32), nullable=False, unique=True),
            sa.Column("fuel_surcharge_usd", sa.Numeric(12, 2), nullable=False),
            sa.Column("port_charge_usd", sa.Numeric(12, 2), nullable=False),
            sa.Column("demand_factor", sa.Numeric(8, 4), nullable=False, server_default="1.0000"),
            sa.Column("risk_surcharge_usd", sa.Numeric(12, 2), nullable=False),
            sa.Column("target_margin_percent", sa.Numeric(6, 2), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
            sa.Column("source", sa.String(length=64), nullable=False, server_default="pricing.csv"),
            sa.Column("updated_by", sa.String(length=36), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index("ix_pricing_records_pricing_id", "pricing_records", ["pricing_id"])
        op.create_index("ix_pricing_records_route_id", "pricing_records", ["route_id"])

    # 3. Margin policies table
    if not _table_exists(inspector, "margin_policies"):
        op.create_table(
            "margin_policies",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("policy_name", sa.String(length=64), nullable=False, unique=True),
            sa.Column("min_margin_percent", sa.Numeric(6, 2), nullable=False, server_default="5.00"),
            sa.Column("max_margin_percent", sa.Numeric(6, 2), nullable=True, server_default="60.00"),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
            sa.Column("updated_by", sa.String(length=36), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 4. Quotations additive columns (preserving existing quotations safely)
    if _table_exists(inspector, "quotations"):
        quotation_cols = [
            ("pricing_record_id", sa.Column("pricing_record_id", sa.String(length=32), nullable=True)),
            ("fuel_surcharge_usd", sa.Column("fuel_surcharge_usd", sa.Numeric(12, 2), nullable=True)),
            ("port_charge_usd", sa.Column("port_charge_usd", sa.Numeric(12, 2), nullable=True)),
            ("risk_surcharge_usd", sa.Column("risk_surcharge_usd", sa.Numeric(12, 2), nullable=True)),
            ("demand_factor", sa.Column("demand_factor", sa.Numeric(8, 4), nullable=True)),
            ("operating_cost_usd", sa.Column("operating_cost_usd", sa.Numeric(12, 2), nullable=True)),
            ("target_margin_percent", sa.Column("target_margin_percent", sa.Numeric(6, 2), nullable=True)),
            ("actual_margin_percent", sa.Column("actual_margin_percent", sa.Numeric(6, 2), nullable=True)),
            ("selling_price_usd", sa.Column("selling_price_usd", sa.Numeric(12, 2), nullable=True)),
            ("expected_profit_usd", sa.Column("expected_profit_usd", sa.Numeric(12, 2), nullable=True)),
            ("weight_validation_status", sa.Column("weight_validation_status", sa.String(length=255), nullable=True)),
            ("pricing_explanation", sa.Column("pricing_explanation", sa.Text(), nullable=True)),
            ("base_currency", sa.Column("base_currency", sa.String(length=8), nullable=False, server_default="USD")),
            ("display_currency", sa.Column("display_currency", sa.String(length=8), nullable=False, server_default="USD")),
            ("original_amount", sa.Column("original_amount", sa.Numeric(12, 2), nullable=True)),
            ("exchange_rate", sa.Column("exchange_rate", sa.Numeric(14, 6), nullable=True)),
            ("converted_amount", sa.Column("converted_amount", sa.Numeric(14, 2), nullable=True)),
            ("exchange_rate_source", sa.Column("exchange_rate_source", sa.String(length=128), nullable=True)),
            ("exchange_rate_timestamp", sa.Column("exchange_rate_timestamp", sa.DateTime(timezone=True), nullable=True)),
            ("is_snapshot_locked", sa.Column("is_snapshot_locked", sa.Boolean(), nullable=False, server_default=sa.text("false"))),
        ]
        for col_name, col_def in quotation_cols:
            if not _column_exists(inspector, "quotations", col_name):
                op.add_column("quotations", col_def)


def downgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)

    if _table_exists(inspector, "quotations"):
        for col_name in [
            "is_snapshot_locked",
            "exchange_rate_timestamp",
            "exchange_rate_source",
            "converted_amount",
            "exchange_rate",
            "original_amount",
            "display_currency",
            "base_currency",
            "pricing_explanation",
            "weight_validation_status",
            "expected_profit_usd",
            "selling_price_usd",
            "actual_margin_percent",
            "target_margin_percent",
            "operating_cost_usd",
            "demand_factor",
            "risk_surcharge_usd",
            "port_charge_usd",
            "fuel_surcharge_usd",
            "pricing_record_id",
        ]:
            if _column_exists(inspector, "quotations", col_name):
                op.drop_column("quotations", col_name)

    if _table_exists(inspector, "margin_policies"):
        op.drop_table("margin_policies")

    if _table_exists(inspector, "pricing_records"):
        op.drop_table("pricing_records")

    if _table_exists(inspector, "users") and _column_exists(inspector, "users", "preferred_currency"):
        op.drop_column("users", "preferred_currency")

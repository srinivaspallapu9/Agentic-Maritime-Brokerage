"""Add pricing provenance, configurable estimation policy, dataset_route_stops, and quotation fx_data_status.

Revision ID: 20261210_01
Revises: 20261204_01
Create Date: 2026-12-10 13:00:00
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "20261210_01"
down_revision = "20261204_01"
branch_labels = None
depends_on = None


def _table_exists(inspector, table_name: str) -> bool:
    return table_name in inspector.get_table_names()


def _column_exists(inspector, table_name: str, column_name: str) -> bool:
    return any(col["name"] == column_name for col in inspector.get_columns(table_name))


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)

    # 1. dataset_route_stops table
    if not _table_exists(inspector, "dataset_route_stops"):
        op.create_table(
            "dataset_route_stops",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("dataset_route_id", sa.String(length=36), sa.ForeignKey("dataset_routes.id", ondelete="CASCADE"), nullable=False),
            sa.Column("sequence_order", sa.Integer(), nullable=False),
            sa.Column("port_name", sa.String(length=128), nullable=False),
            sa.Column("port_role", sa.String(length=32), nullable=False),
            sa.Column("latitude", sa.Float(), nullable=True),
            sa.Column("longitude", sa.Float(), nullable=True),
            sa.Column("is_verified", sa.Boolean(), nullable=False, server_default=sa.text("true")),
            sa.Column("source", sa.String(length=64), nullable=False, server_default="verified_port_catalog"),
        )
        op.create_index("ix_dataset_route_stops_route_id", "dataset_route_stops", ["dataset_route_id"])

    # 2. pricing_records provenance columns
    if _table_exists(inspector, "pricing_records"):
        p_cols = [
            ("pricing_source", sa.Column("pricing_source", sa.String(length=32), nullable=False, server_default="VERIFIED_TARIFF")),
            ("is_estimated", sa.Column("is_estimated", sa.Boolean(), nullable=False, server_default=sa.text("false"))),
            ("requires_admin_review", sa.Column("requires_admin_review", sa.Boolean(), nullable=False, server_default=sa.text("false"))),
            ("methodology_version", sa.Column("methodology_version", sa.String(length=32), nullable=True, server_default="M2-TARIFF-v1")),
            ("last_updated_at", sa.Column("last_updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now())),
        ]
        for col_name, col_def in p_cols:
            if not _column_exists(inspector, "pricing_records", col_name):
                op.add_column("pricing_records", col_def)

    # 3. margin_policies estimation policy columns
    if _table_exists(inspector, "margin_policies"):
        mp_cols = [
            ("est_fuel_per_nm", sa.Column("est_fuel_per_nm", sa.Numeric(8, 5), nullable=False, server_default="0.01150")),
            ("est_base_port_usd", sa.Column("est_base_port_usd", sa.Numeric(10, 2), nullable=False, server_default="65.00")),
            ("est_transshipment_port_usd", sa.Column("est_transshipment_port_usd", sa.Numeric(10, 2), nullable=False, server_default="5.00")),
            ("est_base_risk_usd", sa.Column("est_base_risk_usd", sa.Numeric(10, 2), nullable=False, server_default="45.00")),
            ("est_transshipment_risk_usd", sa.Column("est_transshipment_risk_usd", sa.Numeric(10, 2), nullable=False, server_default="5.00")),
            ("est_default_demand_factor", sa.Column("est_default_demand_factor", sa.Numeric(8, 4), nullable=False, server_default="1.0000")),
            ("est_default_margin_percent", sa.Column("est_default_margin_percent", sa.Numeric(6, 2), nullable=False, server_default="15.00")),
        ]
        for col_name, col_def in mp_cols:
            if not _column_exists(inspector, "margin_policies", col_name):
                op.add_column("margin_policies", col_def)

    # 4. quotations fx_data_status column
    if _table_exists(inspector, "quotations") and not _column_exists(inspector, "quotations", "fx_data_status"):
        op.add_column("quotations", sa.Column("fx_data_status", sa.String(length=32), nullable=False, server_default="USD_BASE"))


def downgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)

    if _table_exists(inspector, "quotations") and _column_exists(inspector, "quotations", "fx_data_status"):
        op.drop_column("quotations", "fx_data_status")

    if _table_exists(inspector, "margin_policies"):
        for col_name in [
            "est_default_margin_percent",
            "est_default_demand_factor",
            "est_transshipment_risk_usd",
            "est_base_risk_usd",
            "est_transshipment_port_usd",
            "est_base_port_usd",
            "est_fuel_per_nm",
        ]:
            if _column_exists(inspector, "margin_policies", col_name):
                op.drop_column("margin_policies", col_name)

    if _table_exists(inspector, "pricing_records"):
        for col_name in [
            "last_updated_at",
            "methodology_version",
            "requires_admin_review",
            "is_estimated",
            "pricing_source",
        ]:
            if _column_exists(inspector, "pricing_records", col_name):
                op.drop_column("pricing_records", col_name)

    if _table_exists(inspector, "dataset_route_stops"):
        op.drop_table("dataset_route_stops")

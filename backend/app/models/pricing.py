import uuid
from enum import Enum
from datetime import datetime, timezone
from sqlalchemy import Column, String, Numeric, Boolean, DateTime, ForeignKey
from app.database.base import Base


class PricingSourceType(str, Enum):
    VERIFIED_TARIFF = "VERIFIED_TARIFF"
    REFERENCE_ESTIMATE = "REFERENCE_ESTIMATE"
    ADMIN_ENTERED = "ADMIN_ENTERED"


class PricingRecord(Base):
    __tablename__ = "pricing_records"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    pricing_id = Column(String(32), unique=True, nullable=False, index=True)
    route_id = Column(String(32), unique=True, nullable=False, index=True)
    fuel_surcharge_usd = Column(Numeric(12, 2), nullable=False)
    port_charge_usd = Column(Numeric(12, 2), nullable=False)
    demand_factor = Column(Numeric(8, 4), nullable=False, default=1.0000)
    risk_surcharge_usd = Column(Numeric(12, 2), nullable=False)
    target_margin_percent = Column(Numeric(6, 2), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    source = Column(String(64), nullable=False, default="pricing.csv")
    pricing_source = Column(String(32), nullable=False, default=PricingSourceType.VERIFIED_TARIFF.value)
    is_estimated = Column(Boolean, nullable=False, default=False)
    requires_admin_review = Column(Boolean, nullable=False, default=False)
    methodology_version = Column(String(32), nullable=True, default="M2-TARIFF-v1")
    updated_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    last_updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class MarginPolicy(Base):
    __tablename__ = "margin_policies"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    policy_name = Column(String(64), unique=True, nullable=False, default="DEFAULT_BROKERAGE_POLICY")
    min_margin_percent = Column(Numeric(6, 2), nullable=False, default=5.00)
    max_margin_percent = Column(Numeric(6, 2), nullable=True, default=60.00)
    # Admin-configurable reference pricing estimation policy parameters
    est_fuel_per_nm = Column(Numeric(8, 5), nullable=False, default=0.01150)
    est_base_port_usd = Column(Numeric(10, 2), nullable=False, default=65.00)
    est_transshipment_port_usd = Column(Numeric(10, 2), nullable=False, default=5.00)
    est_base_risk_usd = Column(Numeric(10, 2), nullable=False, default=45.00)
    est_transshipment_risk_usd = Column(Numeric(10, 2), nullable=False, default=5.00)
    est_default_demand_factor = Column(Numeric(8, 4), nullable=False, default=1.0000)
    est_default_margin_percent = Column(Numeric(6, 2), nullable=False, default=15.00)
    is_active = Column(Boolean, nullable=False, default=True)
    updated_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

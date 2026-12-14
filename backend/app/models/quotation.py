import uuid
from enum import Enum
from datetime import datetime, timezone, timedelta
from sqlalchemy import Column, String, Float, DateTime, ForeignKey, Index, Integer, Numeric, Boolean, Text
from sqlalchemy.orm import relationship
from app.database.base import Base


class QuotationStatus(str, Enum):
    GENERATED = "GENERATED"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"


class Quotation(Base):
    __tablename__ = "quotations"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    quote_number = Column(String(64), unique=True, nullable=False, index=True)
    customer_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    shipment_id = Column(String(36), ForeignKey("shipment_requests.id", ondelete="CASCADE"), nullable=False, index=True)
    selected_route_id = Column(String(32), nullable=False)
    strategy_used = Column(String(32), nullable=False, default="BALANCED")
    base_freight_usd = Column(Float, nullable=False, default=0.0)
    container_quantity = Column(Integer, nullable=False, default=1)
    estimated_total_usd = Column(Float, nullable=False)
    transit_days = Column(Float, nullable=False, default=0.0)
    status = Column(String(32), nullable=False, default=QuotationStatus.GENERATED.value)
    currency = Column(String(8), nullable=False, default="USD")
    trade_off_explanation = Column(String(1024), nullable=True)
    valid_until = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc) + timedelta(days=30), nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Module 2: Pricing, Margin & Currency Snapshots (Admin internal + Customer safe display)
    pricing_record_id = Column(String(32), nullable=True)
    fuel_surcharge_usd = Column(Numeric(12, 2), nullable=True)
    port_charge_usd = Column(Numeric(12, 2), nullable=True)
    risk_surcharge_usd = Column(Numeric(12, 2), nullable=True)
    demand_factor = Column(Numeric(8, 4), nullable=True)
    operating_cost_usd = Column(Numeric(12, 2), nullable=True)
    target_margin_percent = Column(Numeric(6, 2), nullable=True)
    actual_margin_percent = Column(Numeric(6, 2), nullable=True)
    selling_price_usd = Column(Numeric(12, 2), nullable=True)
    expected_profit_usd = Column(Numeric(12, 2), nullable=True)
    weight_validation_status = Column(String(255), nullable=True)
    pricing_explanation = Column(Text, nullable=True)

    # Currency Conversion Snapshot
    base_currency = Column(String(8), nullable=False, default="USD")
    display_currency = Column(String(8), nullable=False, default="USD")
    original_amount = Column(Numeric(12, 2), nullable=True)
    exchange_rate = Column(Numeric(14, 6), nullable=True)
    converted_amount = Column(Numeric(14, 2), nullable=True)
    exchange_rate_source = Column(String(128), nullable=True)
    fx_data_status = Column(String(32), nullable=False, default="USD_BASE")
    exchange_rate_timestamp = Column(DateTime(timezone=True), nullable=True)
    is_snapshot_locked = Column(Boolean, nullable=False, default=False)

    # Relationships
    customer = relationship("User", back_populates="quotations")
    shipment = relationship("ShipmentRequest", back_populates="quotations")
    routes = relationship("QuotationRoute", back_populates="quotation", cascade="all, delete-orphan")


class QuotationRoute(Base):
    __tablename__ = "quotation_routes"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    quotation_id = Column(String(36), ForeignKey("quotations.id", ondelete="CASCADE"), nullable=False, index=True)
    route_id = Column(String(32), nullable=False)
    origin = Column(String(128), nullable=True)
    destination = Column(String(128), nullable=True)
    distance_nm = Column(Float, nullable=False, default=0.0)
    transit_days = Column(Float, nullable=False, default=0.0)
    transshipments = Column(Integer, nullable=False, default=0)
    route_type = Column(String(32), nullable=False, default="Direct")
    base_freight_usd = Column(Float, nullable=False, default=0.0)
    estimated_total_usd = Column(Float, nullable=False, default=0.0)
    route_score = Column(Float, nullable=False, default=100.0)
    is_cheapest = Column(String(8), nullable=False, default="false")
    is_fastest = Column(String(8), nullable=False, default="false")
    is_balanced = Column(String(8), nullable=False, default="false")

    quotation = relationship("Quotation", back_populates="routes")

from decimal import Decimal
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class PricingStatus(str, Enum):
    SUCCESS = "SUCCESS"
    INSUFFICIENT_PRICING_DATA = "INSUFFICIENT_PRICING_DATA"
    INVALID_PRICING_DATA = "INVALID_PRICING_DATA"
    WEIGHT_VALIDATION_FAILED = "WEIGHT_VALIDATION_FAILED"
    ROUTE_NOT_FOUND = "ROUTE_NOT_FOUND"


class PricingRecordData(BaseModel):
    pricing_id: str
    route_id: str
    fuel_surcharge_usd: Decimal = Field(..., ge=Decimal("0"))
    port_charge_usd: Decimal = Field(..., ge=Decimal("0"))
    demand_factor: Decimal = Field(..., gt=Decimal("0"))
    risk_surcharge_usd: Decimal = Field(..., ge=Decimal("0"))
    target_margin_percent: Decimal = Field(..., ge=Decimal("0"), lt=Decimal("100"))
    is_active: bool = True
    pricing_source: str = "VERIFIED_TARIFF"
    is_estimated: bool = False
    requires_admin_review: bool = False
    methodology_version: Optional[str] = "M2-TARIFF-v1"


class PricingRequest(BaseModel):
    shipment_id: Optional[str] = None
    route_id: str = Field(..., min_length=1)
    origin: str = Field(..., min_length=1)
    destination: str = Field(..., min_length=1)
    cargo_type: Optional[str] = "General Merchandise"
    cargo_weight_kg: float
    container_type: Optional[str] = "20FT Standard"
    container_quantity: int = Field(default=1, ge=1)
    base_freight_usd: Optional[Decimal] = None
    verified_max_weight_per_container_kg: Optional[float] = None


class PricingResult(BaseModel):
    pricing_status: PricingStatus
    pricing_id: Optional[str] = None
    route_id: str
    container_quantity: int = 1
    base_freight_usd: Decimal = Decimal("0.00")
    fuel_surcharge_usd: Decimal = Decimal("0.00")
    port_charge_usd: Decimal = Decimal("0.00")
    risk_surcharge_usd: Decimal = Decimal("0.00")
    demand_factor: Decimal = Decimal("1.00")
    unit_subtotal_usd: Decimal = Decimal("0.00")
    unit_operating_cost_usd: Decimal = Decimal("0.00")
    subtotal_usd: Decimal = Decimal("0.00")
    adjusted_operating_cost_usd: Decimal = Decimal("0.00")
    target_margin_percent: Optional[Decimal] = None
    cargo_weight_kg: float = 0.0
    weight_validation_status: str = ""
    currency: str = "USD"
    is_modeled_adjustment: bool = True
    pricing_source: str = "VERIFIED_TARIFF"
    is_estimated: bool = False
    methodology_version: Optional[str] = None
    calculation_explanation: str = ""
    error_message: Optional[str] = None

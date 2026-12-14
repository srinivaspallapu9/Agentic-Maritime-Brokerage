from datetime import datetime
from decimal import Decimal
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict


class PricingRecordBase(BaseModel):
    pricing_id: str = Field(..., min_length=1, max_length=32)
    route_id: str = Field(..., min_length=1, max_length=32)
    fuel_surcharge_usd: Decimal = Field(..., ge=Decimal("0"))
    port_charge_usd: Decimal = Field(..., ge=Decimal("0"))
    demand_factor: Decimal = Field(..., gt=Decimal("0"))
    risk_surcharge_usd: Decimal = Field(..., ge=Decimal("0"))
    target_margin_percent: Decimal = Field(..., ge=Decimal("0"), lt=Decimal("100"))
    is_active: bool = True


class PricingRecordCreate(PricingRecordBase):
    pricing_source: str = "ADMIN_ENTERED"
    is_estimated: bool = False


class PricingRecordUpdate(BaseModel):
    fuel_surcharge_usd: Optional[Decimal] = Field(default=None, ge=Decimal("0"))
    port_charge_usd: Optional[Decimal] = Field(default=None, ge=Decimal("0"))
    demand_factor: Optional[Decimal] = Field(default=None, gt=Decimal("0"))
    risk_surcharge_usd: Optional[Decimal] = Field(default=None, ge=Decimal("0"))
    target_margin_percent: Optional[Decimal] = Field(default=None, ge=Decimal("0"), lt=Decimal("100"))
    is_active: Optional[bool] = None
    requires_admin_review: Optional[bool] = None


class PricingRecordAdminResponse(BaseModel):
    id: str
    pricing_id: str
    route_id: str
    origin: Optional[str] = None
    destination: Optional[str] = None
    base_freight_usd: Optional[float] = None
    fuel_surcharge_usd: float
    port_charge_usd: float
    demand_factor: float
    risk_surcharge_usd: float
    target_margin_percent: float
    modeled_operating_cost_usd: Optional[float] = None
    modeled_selling_price_usd: Optional[float] = None
    expected_profit_usd: Optional[float] = None
    actual_margin_percent: Optional[float] = None
    route_exists: bool = True
    is_active: bool
    source: str
    pricing_source: str = "VERIFIED_TARIFF"
    is_estimated: bool = False
    requires_admin_review: bool = False
    methodology_version: Optional[str] = None
    last_updated_at: Optional[datetime] = None
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PricingDirectoryPageResponse(BaseModel):
    items: List[PricingRecordAdminResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class PricingValidationReport(BaseModel):
    total_active_routes: int
    total_pricing_records: int
    active_pricing_records: int
    valid_matched_routes: int
    verified_pricing_records: int = 0
    estimated_pricing_records: int = 0
    admin_entered_records: int = 0
    records_requiring_review: int = 0
    coverage_percent: float = 0.0
    routes_missing_pricing: List[str]
    routes_missing_pricing_sample: List[dict]
    orphaned_pricing_records: List[str]
    policy_violations: List[dict]
    is_healthy: bool


class MarginPolicyResponse(BaseModel):
    id: str
    policy_name: str
    min_margin_percent: float
    max_margin_percent: Optional[float] = None
    est_fuel_per_nm: float = 0.0115
    est_base_port_usd: float = 65.0
    est_transshipment_port_usd: float = 5.0
    est_base_risk_usd: float = 45.0
    est_transshipment_risk_usd: float = 5.0
    est_default_demand_factor: float = 1.0
    est_default_margin_percent: float = 15.0
    is_active: bool
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MarginPolicyUpdate(BaseModel):
    min_margin_percent: Decimal = Field(..., ge=Decimal("0"), lt=Decimal("100"))
    max_margin_percent: Optional[Decimal] = Field(default=None, ge=Decimal("0"), lt=Decimal("100"))
    est_fuel_per_nm: Optional[Decimal] = Field(default=None, ge=Decimal("0"))
    est_base_port_usd: Optional[Decimal] = Field(default=None, ge=Decimal("0"))
    est_transshipment_port_usd: Optional[Decimal] = Field(default=None, ge=Decimal("0"))
    est_base_risk_usd: Optional[Decimal] = Field(default=None, ge=Decimal("0"))
    est_transshipment_risk_usd: Optional[Decimal] = Field(default=None, ge=Decimal("0"))
    est_default_demand_factor: Optional[Decimal] = Field(default=None, gt=Decimal("0"))
    est_default_margin_percent: Optional[Decimal] = Field(default=None, ge=Decimal("0"), lt=Decimal("100"))

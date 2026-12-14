from decimal import Decimal
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class MarginStatus(str, Enum):
    SUCCESS = "SUCCESS"
    INVALID_MARGIN = "INVALID_MARGIN"
    BELOW_MINIMUM_MARGIN = "BELOW_MINIMUM_MARGIN"
    EXCEEDS_MAXIMUM_MARGIN = "EXCEEDS_MAXIMUM_MARGIN"
    INVALID_OPERATING_COST = "INVALID_OPERATING_COST"


class MarginPolicyConfig(BaseModel):
    min_margin_percent: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0"), lt=Decimal("100"))
    max_margin_percent: Optional[Decimal] = Field(default=None, ge=Decimal("0"), lt=Decimal("100"))


class MarginRequest(BaseModel):
    route_id: str = Field(..., min_length=1)
    pricing_id: Optional[str] = None
    adjusted_operating_cost_usd: Decimal
    target_margin_percent: Decimal
    container_quantity: int = Field(default=1, ge=1)
    policy: Optional[MarginPolicyConfig] = None


class MarginResult(BaseModel):
    margin_status: MarginStatus
    route_id: str
    pricing_id: Optional[str] = None
    operating_cost_usd: Decimal = Decimal("0.00")
    target_margin_percent: Decimal = Decimal("0.00")
    applied_margin_percent: Decimal = Decimal("0.00")
    recommended_selling_price_usd: Decimal = Decimal("0.00")
    unit_selling_price_usd: Decimal = Decimal("0.00")
    expected_profit_usd: Decimal = Decimal("0.00")
    actual_margin_percent: Decimal = Decimal("0.00")
    min_margin_percent: Optional[Decimal] = None
    max_margin_percent: Optional[Decimal] = None
    explanation: str = ""
    error_message: Optional[str] = None

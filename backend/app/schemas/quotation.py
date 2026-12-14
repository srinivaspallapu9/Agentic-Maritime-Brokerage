from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict


class QuotationRouteSchema(BaseModel):
    id: Optional[str] = None
    route_id: str
    origin: Optional[str] = None
    destination: Optional[str] = None
    distance_nm: float
    transit_days: float
    transshipments: int
    route_type: str
    route_score: float
    is_cheapest: str = "false"
    is_fastest: str = "false"
    is_balanced: str = "false"

    model_config = ConfigDict(from_attributes=True)


class QuotationCreate(BaseModel):
    shipment_id: str
    selected_route_id: str
    strategy_used: str = "BALANCED"  # COST, SPEED, BALANCED
    trade_off_explanation: Optional[str] = None
    target_currency: Optional[str] = None
    expected_origin: Optional[str] = None
    expected_destination: Optional[str] = None
    expected_dataset_version: Optional[str] = None


class QuotationCustomerResponse(BaseModel):
    """
    Customer-safe commercial quotation response.
    Explicitly omits internal carrier purchase costs, surcharges, operating cost, target margin, and profit.
    """
    id: str
    quote_number: str
    shipment_id: str
    customer_id: str
    status: str
    selected_route_id: str
    strategy_used: str
    origin: Optional[str] = None
    destination: Optional[str] = None
    distance_nm: Optional[float] = None
    transshipments: Optional[int] = None
    route_type: Optional[str] = None
    container_type: Optional[str] = None
    container_quantity: int
    cargo_weight_kg: Optional[float] = None
    weight_validation_status: Optional[str] = None
    transit_days: float
    estimated_total_usd: float
    base_currency: str = "USD"
    display_currency: str = "USD"
    original_amount: Optional[float] = None
    exchange_rate: Optional[float] = None
    converted_amount: Optional[float] = None
    exchange_rate_source: Optional[str] = None
    fx_data_status: Optional[str] = "USD_BASE"
    exchange_rate_timestamp: Optional[datetime] = None
    currency: str = "USD"
    trade_off_explanation: Optional[str] = None
    valid_until: Optional[datetime] = None
    created_at: datetime
    is_snapshot_locked: bool = False

    model_config = ConfigDict(from_attributes=True)


class QuotationDetailResponse(QuotationCustomerResponse):
    routes: List[QuotationRouteSchema] = []

    model_config = ConfigDict(from_attributes=True)


class QuotationResponse(QuotationCustomerResponse):
    """Alias for customer-safe quotation list/create responses."""
    pass


class QuotationAdminResponse(BaseModel):
    id: str
    quote_number: str
    shipment_id: str
    customer_id: str
    customer_email: Optional[str] = None
    customer_name: Optional[str] = None
    origin: Optional[str] = None
    destination: Optional[str] = None
    status: str
    selected_route_id: str
    strategy_used: str
    container_quantity: int
    transit_days: float
    pricing_record_id: Optional[str] = None
    base_freight_usd: float
    fuel_surcharge_usd: Optional[float] = None
    port_charge_usd: Optional[float] = None
    risk_surcharge_usd: Optional[float] = None
    demand_factor: Optional[float] = None
    operating_cost_usd: Optional[float] = None
    target_margin_percent: Optional[float] = None
    actual_margin_percent: Optional[float] = None
    selling_price_usd: Optional[float] = None
    expected_profit_usd: Optional[float] = None
    estimated_total_usd: float
    base_currency: str = "USD"
    display_currency: str = "USD"
    original_amount: Optional[float] = None
    exchange_rate: Optional[float] = None
    converted_amount: Optional[float] = None
    exchange_rate_source: Optional[str] = None
    fx_data_status: Optional[str] = "USD_BASE"
    exchange_rate_timestamp: Optional[datetime] = None
    weight_validation_status: Optional[str] = None
    pricing_explanation: Optional[str] = None
    trade_off_explanation: Optional[str] = None
    valid_until: Optional[datetime] = None
    created_at: datetime
    is_snapshot_locked: bool = False

    model_config = ConfigDict(from_attributes=True)

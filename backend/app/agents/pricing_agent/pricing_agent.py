from decimal import Decimal
from typing import Optional
import pandas as pd
from sqlalchemy.orm import Session

from app.core.config import settings
from app.agents.route_agent.loader import RouteDatasetLoader
from app.agents.pricing_agent.pricing_models import (
    PricingRequest,
    PricingResult,
    PricingStatus,
)
from app.agents.pricing_agent.pricing_loader import PricingDatasetLoader
from app.agents.pricing_agent.pricing_validator import validate_shipment_weight
from app.agents.pricing_agent.pricing_calculator import calculate_operating_cost
from app.agents.pricing_agent.pricing_explainer import build_pricing_explanation


class PricingException(Exception):
    def __init__(self, status: PricingStatus, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


class PricingIntelligenceAgent:
    """
    Autonomous Pricing Intelligence Agent for FreightQuote AI.
    Determines the verified operational cost for a selected route and shipment
    using Decimal arithmetic, dataset surcharge lookup, modeled demand adjustment,
    and honest weight validation.
    """

    def __init__(
        self,
        route_loader: Optional[RouteDatasetLoader] = None,
        pricing_loader: Optional[PricingDatasetLoader] = None,
    ):
        self.route_loader = route_loader or RouteDatasetLoader.get_instance()
        self.pricing_loader = pricing_loader or PricingDatasetLoader.get_instance()

    @classmethod
    def evaluate_pricing(
        cls,
        request: PricingRequest,
        custom_routes_df: Optional[pd.DataFrame] = None,
        custom_pricing_df: Optional[pd.DataFrame] = None,
        db: Optional[Session] = None,
    ) -> PricingResult:
        agent = cls()
        return agent.evaluate(
            request=request,
            custom_routes_df=custom_routes_df,
            custom_pricing_df=custom_pricing_df,
            db=db,
        )

    def evaluate(
        self,
        request: PricingRequest,
        custom_routes_df: Optional[pd.DataFrame] = None,
        custom_pricing_df: Optional[pd.DataFrame] = None,
        db: Optional[Session] = None,
    ) -> PricingResult:
        # 1. Load active routes and locate route_id
        routes_df = custom_routes_df if custom_routes_df is not None else self.route_loader.get_dataframe(db=db)
        if routes_df is None or routes_df.empty:
            return PricingResult(
                pricing_status=PricingStatus.ROUTE_NOT_FOUND,
                route_id=request.route_id,
                container_quantity=request.container_quantity,
                cargo_weight_kg=request.cargo_weight_kg,
                error_message="Active route dataset is empty; cannot verify route pricing.",
            )

        route_match = routes_df[routes_df["route_id"].astype(str).str.strip() == request.route_id.strip()]
        if route_match.empty:
            return PricingResult(
                pricing_status=PricingStatus.ROUTE_NOT_FOUND,
                route_id=request.route_id,
                container_quantity=request.container_quantity,
                cargo_weight_kg=request.cargo_weight_kg,
                error_message=f"Selected route '{request.route_id}' does not exist in the active routes dataset.",
            )

        route_row = route_match.iloc[0]
        base_freight_usd = (
            Decimal(str(request.base_freight_usd))
            if request.base_freight_usd is not None
            else Decimal(str(route_row["base_freight_usd"]))
        )

        # 2. Validate shipment weight without double-counting or fabricating caps
        max_weight_limit = (
            request.verified_max_weight_per_container_kg
            if request.verified_max_weight_per_container_kg is not None
            else settings.VERIFIED_MAX_WEIGHT_PER_CONTAINER_KG
        )
        weight_ok, weight_code, weight_msg = validate_shipment_weight(
            cargo_weight_kg=request.cargo_weight_kg,
            container_quantity=request.container_quantity,
            container_type=request.container_type,
            verified_max_weight_per_container_kg=max_weight_limit,
        )
        if not weight_ok:
            return PricingResult(
                pricing_status=PricingStatus.WEIGHT_VALIDATION_FAILED,
                route_id=request.route_id,
                container_quantity=request.container_quantity,
                base_freight_usd=base_freight_usd,
                cargo_weight_kg=request.cargo_weight_kg,
                weight_validation_status=f"{weight_code}: {weight_msg}",
                error_message=weight_msg,
            )

        # 3. Match route_id against active pricing dataset (never invent missing records)
        pricing_df = custom_pricing_df if custom_pricing_df is not None else self.pricing_loader.get_dataframe(db=db)
        if pricing_df is None or pricing_df.empty:
            return PricingResult(
                pricing_status=PricingStatus.INSUFFICIENT_PRICING_DATA,
                route_id=request.route_id,
                container_quantity=request.container_quantity,
                base_freight_usd=base_freight_usd,
                cargo_weight_kg=request.cargo_weight_kg,
                weight_validation_status=f"{weight_code}: {weight_msg}",
                error_message=f"Insufficient pricing data: no active pricing records found for route '{request.route_id}'.",
            )

        if "is_active" in pricing_df.columns:
            active_pricing = pricing_df[pricing_df["is_active"] == True]
        else:
            active_pricing = pricing_df

        pricing_match = active_pricing[active_pricing["route_id"].astype(str).str.strip() == request.route_id.strip()]
        if pricing_match.empty:
            return PricingResult(
                pricing_status=PricingStatus.INSUFFICIENT_PRICING_DATA,
                route_id=request.route_id,
                container_quantity=request.container_quantity,
                base_freight_usd=base_freight_usd,
                cargo_weight_kg=request.cargo_weight_kg,
                weight_validation_status=f"{weight_code}: {weight_msg}",
                error_message=f"Insufficient pricing data: route '{request.route_id}' has no valid active pricing record.",
            )

        if len(pricing_match) > 1:
            return PricingResult(
                pricing_status=PricingStatus.INVALID_PRICING_DATA,
                route_id=request.route_id,
                container_quantity=request.container_quantity,
                base_freight_usd=base_freight_usd,
                cargo_weight_kg=request.cargo_weight_kg,
                weight_validation_status=f"{weight_code}: {weight_msg}",
                error_message=f"Invalid pricing data: multiple active pricing records exist for route '{request.route_id}'.",
            )

        p_row = pricing_match.iloc[0]
        if bool(p_row.get("requires_admin_review", False)):
            return PricingResult(
                pricing_status=PricingStatus.INSUFFICIENT_PRICING_DATA,
                pricing_id=str(p_row.get("pricing_id", "")).strip() or None,
                route_id=request.route_id,
                container_quantity=request.container_quantity,
                base_freight_usd=base_freight_usd,
                cargo_weight_kg=request.cargo_weight_kg,
                weight_validation_status=f"{weight_code}: {weight_msg}",
                error_message=f"Pricing record for route '{request.route_id}' requires Admin review before quotation can be issued.",
            )

        try:
            pricing_id = str(p_row["pricing_id"]).strip()
            fuel = Decimal(str(p_row["fuel_surcharge_usd"]))
            port = Decimal(str(p_row["port_charge_usd"]))
            risk = Decimal(str(p_row["risk_surcharge_usd"]))
            demand_factor = Decimal(str(p_row["demand_factor"]))
            target_margin = Decimal(str(p_row["target_margin_percent"]))
            pricing_source = str(p_row.get("pricing_source", "VERIFIED_TARIFF") or "VERIFIED_TARIFF")
            is_estimated = bool(p_row.get("is_estimated", False))
            methodology_version = str(p_row.get("methodology_version", "") or "") or None
        except Exception as exc:
            return PricingResult(
                pricing_status=PricingStatus.INVALID_PRICING_DATA,
                route_id=request.route_id,
                container_quantity=request.container_quantity,
                base_freight_usd=base_freight_usd,
                cargo_weight_kg=request.cargo_weight_kg,
                weight_validation_status=f"{weight_code}: {weight_msg}",
                error_message=f"Malformed pricing record for route '{request.route_id}': {exc}",
            )

        if fuel < Decimal("0") or port < Decimal("0") or risk < Decimal("0") or demand_factor <= Decimal("0") or target_margin < Decimal("0") or target_margin >= Decimal("100"):
            return PricingResult(
                pricing_status=PricingStatus.INVALID_PRICING_DATA,
                pricing_id=pricing_id,
                route_id=request.route_id,
                container_quantity=request.container_quantity,
                base_freight_usd=base_freight_usd,
                cargo_weight_kg=request.cargo_weight_kg,
                weight_validation_status=f"{weight_code}: {weight_msg}",
                error_message=f"Pricing record '{pricing_id}' for route '{request.route_id}' violates numeric constraints.",
            )

        # 4. Compute operating cost with Decimal arithmetic
        calc = calculate_operating_cost(
            base_freight_usd=base_freight_usd,
            fuel_surcharge_usd=fuel,
            port_charge_usd=port,
            risk_surcharge_usd=risk,
            demand_factor=demand_factor,
            container_quantity=request.container_quantity,
        )

        explanation = build_pricing_explanation(
            pricing_id=pricing_id,
            route_id=request.route_id,
            base_freight_usd=base_freight_usd,
            fuel_surcharge_usd=fuel,
            port_charge_usd=port,
            risk_surcharge_usd=risk,
            demand_factor=demand_factor,
            subtotal_usd=calc["subtotal_usd"],
            adjusted_operating_cost_usd=calc["adjusted_operating_cost_usd"],
            container_quantity=request.container_quantity,
            weight_note=weight_msg,
        )

        return PricingResult(
            pricing_status=PricingStatus.SUCCESS,
            pricing_id=pricing_id,
            route_id=request.route_id,
            container_quantity=request.container_quantity,
            base_freight_usd=base_freight_usd,
            fuel_surcharge_usd=fuel,
            port_charge_usd=port,
            risk_surcharge_usd=risk,
            demand_factor=demand_factor,
            unit_subtotal_usd=calc["unit_subtotal_usd"],
            unit_operating_cost_usd=calc["unit_operating_cost_usd"],
            subtotal_usd=calc["subtotal_usd"],
            adjusted_operating_cost_usd=calc["adjusted_operating_cost_usd"],
            target_margin_percent=target_margin,
            cargo_weight_kg=request.cargo_weight_kg,
            weight_validation_status=f"{weight_code}: {weight_msg}",
            currency="USD",
            is_modeled_adjustment=True,
            pricing_source=pricing_source,
            is_estimated=is_estimated,
            methodology_version=methodology_version,
            calculation_explanation=explanation,
        )

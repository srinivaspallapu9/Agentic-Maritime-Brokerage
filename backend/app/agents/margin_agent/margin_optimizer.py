from decimal import Decimal
from typing import Optional
from app.agents.margin_agent.margin_models import (
    MarginPolicyConfig,
    MarginResult,
    MarginStatus,
)
from app.agents.margin_agent.margin_validator import validate_margin_inputs
from app.agents.margin_agent.margin_calculator import calculate_selling_price


def optimize_margin(
    route_id: str,
    operating_cost_usd: Decimal,
    target_margin_percent: Decimal,
    container_quantity: int = 1,
    pricing_id: Optional[str] = None,
    policy: Optional[MarginPolicyConfig] = None,
) -> MarginResult:
    """
    Executes margin policy validation and true margin pricing calculation.
    """
    is_valid, status_code, msg = validate_margin_inputs(
        operating_cost_usd=operating_cost_usd,
        target_margin_percent=target_margin_percent,
        policy=policy,
    )

    min_m = policy.min_margin_percent if policy else None
    max_m = policy.max_margin_percent if policy else None

    if not is_valid:
        return MarginResult(
            margin_status=status_code,
            route_id=route_id,
            pricing_id=pricing_id,
            operating_cost_usd=operating_cost_usd,
            target_margin_percent=target_margin_percent,
            applied_margin_percent=Decimal("0.00"),
            min_margin_percent=min_m,
            max_margin_percent=max_m,
            error_message=msg,
        )

    calc = calculate_selling_price(
        operating_cost_usd=operating_cost_usd,
        target_margin_percent=target_margin_percent,
        container_quantity=container_quantity,
    )

    explanation = (
        f"True margin pricing applied on operating cost ${operating_cost_usd:,.2f} USD "
        f"with target margin {target_margin_percent}% (Selling Price = Cost / (1 - {target_margin_percent / Decimal('100')})). "
        f"Recommended Selling Price: ${calc['selling_price_usd']:,.2f} USD; "
        f"Expected Brokerage Profit: ${calc['expected_profit_usd']:,.2f} USD "
        f"(Actual Margin: {calc['actual_margin_percent']}%)."
    )

    return MarginResult(
        margin_status=MarginStatus.SUCCESS,
        route_id=route_id,
        pricing_id=pricing_id,
        operating_cost_usd=operating_cost_usd,
        target_margin_percent=target_margin_percent,
        applied_margin_percent=target_margin_percent,
        recommended_selling_price_usd=calc["selling_price_usd"],
        unit_selling_price_usd=calc["unit_selling_price_usd"],
        expected_profit_usd=calc["expected_profit_usd"],
        actual_margin_percent=calc["actual_margin_percent"],
        min_margin_percent=min_m,
        max_margin_percent=max_m,
        explanation=explanation,
    )

from decimal import Decimal
from typing import Optional, Tuple
from app.agents.margin_agent.margin_models import MarginPolicyConfig, MarginStatus


def validate_margin_inputs(
    operating_cost_usd: Decimal,
    target_margin_percent: Decimal,
    policy: Optional[MarginPolicyConfig] = None,
) -> Tuple[bool, MarginStatus, str]:
    """
    Validates operating cost, target margin percent, and authoritative admin margin bounds.
    Rejects margin >= 100%, margin < 0%, or policy violations rather than silently overriding.
    """
    if operating_cost_usd is None or operating_cost_usd <= Decimal("0"):
        return (
            False,
            MarginStatus.INVALID_OPERATING_COST,
            f"Operating cost must be greater than $0.00 USD, got {operating_cost_usd}.",
        )

    if target_margin_percent is None or target_margin_percent < Decimal("0") or target_margin_percent >= Decimal("100"):
        return (
            False,
            MarginStatus.INVALID_MARGIN,
            f"Target margin must be >= 0% and strictly < 100%, got {target_margin_percent}%.",
        )

    if policy is not None:
        if policy.min_margin_percent is not None and target_margin_percent < policy.min_margin_percent:
            return (
                False,
                MarginStatus.BELOW_MINIMUM_MARGIN,
                (
                    f"Route target margin ({target_margin_percent}%) is below the authoritative "
                    f"minimum margin policy ({policy.min_margin_percent}%). Quotation blocked."
                ),
            )

        if policy.max_margin_percent is not None and target_margin_percent > policy.max_margin_percent:
            return (
                False,
                MarginStatus.EXCEEDS_MAXIMUM_MARGIN,
                (
                    f"Route target margin ({target_margin_percent}%) exceeds the authoritative "
                    f"maximum margin policy ({policy.max_margin_percent}%). Quotation blocked."
                ),
            )

    return True, MarginStatus.SUCCESS, "Margin inputs and policy checks passed."

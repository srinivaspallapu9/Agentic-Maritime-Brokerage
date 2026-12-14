from decimal import Decimal, ROUND_HALF_UP
from typing import Dict

TWO_DP = Decimal("0.01")


def round_usd(val: Decimal) -> Decimal:
    return val.quantize(TWO_DP, rounding=ROUND_HALF_UP)


def calculate_selling_price(
    operating_cost_usd: Decimal,
    target_margin_percent: Decimal,
    container_quantity: int = 1,
) -> Dict[str, Decimal]:
    """
    True Profit Margin Calculation (NOT markup):
      Margin Decimal = Target Margin % / 100
      Selling Price = Operating Cost / (1 - Margin Decimal)
      Expected Profit = Selling Price - Operating Cost
      Actual Margin % = (Expected Profit / Selling Price) * 100
    """
    if operating_cost_usd <= Decimal("0"):
        raise ValueError("operating_cost_usd must be positive.")
    if target_margin_percent < Decimal("0") or target_margin_percent >= Decimal("100"):
        raise ValueError("target_margin_percent must be >= 0 and < 100.")
    if container_quantity < 1:
        raise ValueError("container_quantity must be >= 1.")

    margin_decimal = target_margin_percent / Decimal("100")
    divisor = Decimal("1") - margin_decimal
    if divisor <= Decimal("0"):
        raise ValueError("1 - margin_decimal must be positive.")

    raw_selling_price = operating_cost_usd / divisor
    selling_price = round_usd(raw_selling_price)
    expected_profit = round_usd(selling_price - operating_cost_usd)

    actual_margin_percent = (
        ((expected_profit / selling_price) * Decimal("100")).quantize(TWO_DP, rounding=ROUND_HALF_UP)
        if selling_price > Decimal("0")
        else Decimal("0.00")
    )
    unit_selling_price = round_usd(selling_price / Decimal(str(container_quantity)))

    return {
        "selling_price_usd": selling_price,
        "unit_selling_price_usd": unit_selling_price,
        "expected_profit_usd": expected_profit,
        "actual_margin_percent": actual_margin_percent,
    }

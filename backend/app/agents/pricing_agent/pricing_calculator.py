from decimal import Decimal, ROUND_HALF_UP
from typing import Dict

TWO_DP = Decimal("0.01")


def round_usd(amount: Decimal) -> Decimal:
    return amount.quantize(TWO_DP, rounding=ROUND_HALF_UP)


def calculate_operating_cost(
    base_freight_usd: Decimal,
    fuel_surcharge_usd: Decimal,
    port_charge_usd: Decimal,
    risk_surcharge_usd: Decimal,
    demand_factor: Decimal,
    container_quantity: int = 1,
) -> Dict[str, Decimal]:
    """
    Deterministic Decimal calculation for operating cost:
    Base Charges = Base Freight + Fuel Surcharge + Port Charge + Risk Surcharge
    Adjusted Operating Cost = Base Charges * Demand Factor
    Scales cleanly by container_quantity for multi-container shipments.
    """
    if container_quantity < 1:
        raise ValueError("container_quantity must be >= 1")
    if base_freight_usd < Decimal("0") or fuel_surcharge_usd < Decimal("0") or port_charge_usd < Decimal("0") or risk_surcharge_usd < Decimal("0"):
        raise ValueError("Monetary charge components must be non-negative.")
    if demand_factor <= Decimal("0"):
        raise ValueError("demand_factor must be greater than zero.")

    unit_base_charges = base_freight_usd + fuel_surcharge_usd + port_charge_usd + risk_surcharge_usd
    unit_subtotal = round_usd(unit_base_charges)
    unit_adjusted = round_usd(unit_base_charges * demand_factor)

    qty = Decimal(str(container_quantity))
    total_base_charges = unit_base_charges * qty
    subtotal = round_usd(total_base_charges)
    adjusted_operating_cost = round_usd(total_base_charges * demand_factor)

    return {
        "unit_subtotal_usd": unit_subtotal,
        "unit_operating_cost_usd": unit_adjusted,
        "subtotal_usd": subtotal,
        "adjusted_operating_cost_usd": adjusted_operating_cost,
    }

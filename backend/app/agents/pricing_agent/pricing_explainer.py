from decimal import Decimal


def build_pricing_explanation(
    pricing_id: str,
    route_id: str,
    base_freight_usd: Decimal,
    fuel_surcharge_usd: Decimal,
    port_charge_usd: Decimal,
    risk_surcharge_usd: Decimal,
    demand_factor: Decimal,
    subtotal_usd: Decimal,
    adjusted_operating_cost_usd: Decimal,
    container_quantity: int,
    weight_note: str,
) -> str:
    """
    Generates an honest, transparent audit explanation for the Pricing Intelligence Agent.
    """
    if demand_factor < Decimal("1"):
        pct = ((Decimal("1") - demand_factor) * Decimal("100")).quantize(Decimal("0.01"))
        demand_desc = f"modeled demand adjustment factor {demand_factor} (-{pct}% market adjustment)"
    elif demand_factor > Decimal("1"):
        pct = ((demand_factor - Decimal("1")) * Decimal("100")).quantize(Decimal("0.01"))
        demand_desc = f"modeled demand adjustment factor {demand_factor} (+{pct}% market adjustment)"
    else:
        demand_desc = f"modeled demand adjustment factor {demand_factor} (neutral)"

    return (
        f"Pricing record {pricing_id} applied to route {route_id} for {container_quantity} container(s). "
        f"Per-unit modeled charges: Base Freight ${base_freight_usd:,.2f} + Fuel ${fuel_surcharge_usd:,.2f} + "
        f"Port ${port_charge_usd:,.2f} + Risk ${risk_surcharge_usd:,.2f}. "
        f"Base Charges Subtotal: ${subtotal_usd:,.2f} USD. Applied {demand_desc} -> "
        f"Modeled Adjusted Operating Cost: ${adjusted_operating_cost_usd:,.2f} USD (synthetic CSV dataset pricing, not a live carrier market quote). "
        f"{weight_note}"
    )

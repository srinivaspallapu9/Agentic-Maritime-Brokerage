from typing import Optional, List
from app.agents.route_agent.schemas import RouteCandidate, OptimizationPriority

def generate_recommendation_explanation(
    recommended: RouteCandidate,
    priority: OptimizationPriority,
    candidates: List[RouteCandidate],
    cheapest: Optional[RouteCandidate],
    fastest: Optional[RouteCandidate],
    balanced: Optional[RouteCandidate]
) -> str:
    """
    Generates a factual, transparent, data-driven explanation for the selected route.
    """
    total = len(candidates)
    lane = f"{recommended.origin} to {recommended.destination}"

    if total == 1:
        trans_text = "direct service" if recommended.transshipments == 0 else f"{recommended.transshipments} transshipment(s)"
        return (
            f"Route {recommended.route_id} is the only registered service for {lane}. "
            f"It provides {trans_text} ({recommended.route_type}) at ${recommended.base_freight_usd:,.2f} base ocean freight "
            f"with an estimated transit duration of {recommended.transit_days:.1f} days across {recommended.distance_nm:,.0f} nautical miles."
        )

    points: List[str] = []

    if priority == OptimizationPriority.COST:
        points.append(
            f"Route {recommended.route_id} is recommended under COST priority because it offers the lowest base ocean freight "
            f"at ${recommended.base_freight_usd:,.2f} among all {total} matching routes on the {lane} corridor."
        )
        if fastest and fastest.route_id != recommended.route_id:
            extra_days = round(recommended.transit_days - fastest.transit_days, 1)
            savings = round(fastest.base_freight_usd - recommended.base_freight_usd, 2)
            points.append(
                f"Trade-off: Saves ${savings:,.2f} compared to the fastest alternative ({fastest.route_id}) "
                f"with an additional transit time of {extra_days:.1f} day(s)."
            )

    elif priority == OptimizationPriority.SPEED:
        points.append(
            f"Route {recommended.route_id} is recommended under SPEED priority because it achieves the shortest transit duration "
            f"of {recommended.transit_days:.1f} days across {recommended.distance_nm:,.0f} nautical miles."
        )
        if recommended.transshipments == 0:
            points.append("It provides direct point-to-point service with zero intermediate port transshipments.")
        else:
            points.append(f"It involves {recommended.transshipments} transshipment handling(s).")
            
        if cheapest and cheapest.route_id != recommended.route_id:
            saved_days = round(cheapest.transit_days - recommended.transit_days, 1)
            premium = round(recommended.base_freight_usd - cheapest.base_freight_usd, 2)
            points.append(
                f"Trade-off: Delivers cargo {saved_days:.1f} day(s) faster than the lowest-cost alternative ({cheapest.route_id}) "
                f"at a freight premium of ${premium:,.2f}."
            )

    else:  # BALANCED
        next_best = max(
            (candidate for candidate in candidates if candidate.route_id != recommended.route_id),
            key=lambda candidate: candidate.balanced_score,
        )
        score_margin = round(recommended.balanced_score - next_best.balanced_score, 1)
        points.append(
            f"Route {recommended.route_id} is selected under BALANCED priority with the highest composite multi-attribute score "
            f"of {recommended.balanced_score:.1f}/100 across {total} alternatives on the {lane} corridor. "
            f"The next-highest route is {next_best.route_id} at {next_best.balanced_score:.1f}/100, "
            f"a {score_margin:.1f}-point difference."
        )
        points.append(
            f"Performance Profile: ${recommended.base_freight_usd:,.2f} base ocean freight, {recommended.transit_days:.1f} transit days, "
            f"{recommended.transshipments} transshipment(s), and {recommended.distance_nm:,.0f} nautical miles ({recommended.route_type})."
        )
        
        # Comparative trade-offs
        tradeoffs = []
        if recommended.diff_cheapest_usd == 0:
            tradeoffs.append("Matches the lowest available freight rate on the corridor")
        else:
            tradeoffs.append(f"Carries a modest ${recommended.diff_cheapest_usd:,.2f} (+{recommended.pct_cheapest_diff}%) freight variance above the lowest rate")

        if recommended.diff_fastest_days == 0:
            tradeoffs.append("matches the fastest transit speed on the corridor")
        else:
            tradeoffs.append(f"adds {recommended.diff_fastest_days:.1f} day(s) (+{recommended.pct_fastest_diff}%) vs the fastest route")

        if recommended.transshipments == 0:
            tradeoffs.append("eliminates cargo handling risk via direct carriage")

        points.append("Comparative Context: " + "; ".join(tradeoffs) + ".")

    return " ".join(points)

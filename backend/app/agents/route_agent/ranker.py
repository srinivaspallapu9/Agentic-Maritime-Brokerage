from typing import List, Tuple, Optional
from app.agents.route_agent.schemas import RouteCandidate, OptimizationPriority

def rank_candidates(
    candidates: List[RouteCandidate],
    priority: OptimizationPriority = OptimizationPriority.BALANCED
) -> Tuple[Optional[RouteCandidate], Optional[RouteCandidate], Optional[RouteCandidate], List[RouteCandidate]]:
    """
    Identifies:
    1. Cheapest Route (lowest base_freight_usd)
    2. Fastest Route (lowest transit_days)
    3. Balanced Route (highest balanced_score)
    4. Ranked alternatives list sorted deterministically according to the requested priority.
    """
    if not candidates:
        return None, None, None, []

    # 1. Cheapest Candidate (Lowest base freight, tie-break by transit_days, distance_nm)
    cheapest = min(
        candidates,
        key=lambda c: (c.base_freight_usd, c.transit_days, c.distance_nm, c.route_id)
    )

    # 2. Fastest Candidate (Lowest transit days, tie-break by base_freight_usd, transshipments)
    fastest = min(
        candidates,
        key=lambda c: (c.transit_days, c.base_freight_usd, c.transshipments, c.route_id)
    )

    # 3. Balanced Candidate (Highest balanced score, tie-break by base_freight_usd, transit_days)
    balanced = max(
        candidates,
        key=lambda c: (c.balanced_score, -c.base_freight_usd, -c.transit_days, c.route_id)
    )

    # 4. Sort all candidates according to requested priority
    if priority == OptimizationPriority.COST:
        sorted_candidates = sorted(
            candidates,
            key=lambda c: (c.base_freight_usd, c.transit_days, c.distance_nm, c.route_id)
        )
    elif priority == OptimizationPriority.SPEED:
        sorted_candidates = sorted(
            candidates,
            key=lambda c: (c.transit_days, c.base_freight_usd, c.transshipments, c.route_id)
        )
    else:  # BALANCED
        sorted_candidates = sorted(
            candidates,
            key=lambda c: (-c.balanced_score, c.base_freight_usd, c.transit_days, c.route_id)
        )

    # Assign 1-based ranks
    for rank_idx, cand in enumerate(sorted_candidates, start=1):
        cand.rank = rank_idx

    return cheapest, fastest, balanced, sorted_candidates

import pandas as pd
from typing import List, Dict, Any, Optional
from app.agents.route_agent.schemas import RouteCandidate
from app.core.config import settings

def min_max_normalize_inverted(series: pd.Series) -> pd.Series:
    """
    Min-Max normalization where lower values are better.
    Formula: normalized = (val - min) / (max - min)
    Inverted score component: (1.0 - normalized)
    If all values are identical (max == min), returns 1.0 (perfect score).
    """
    val_min = series.min()
    val_max = series.max()
    
    if pd.isna(val_min) or pd.isna(val_max) or val_max == val_min:
        return pd.Series(1.0, index=series.index)
    
    # 0.0 is best (min), 1.0 is worst (max)
    normalized = (series - val_min) / (val_max - val_min)
    # Inverted: 1.0 is best, 0.0 is worst
    return 1.0 - normalized

def score_and_rank_candidates(
    matched_df: pd.DataFrame,
    weight_cost: Optional[float] = None,
    weight_transit: Optional[float] = None,
    weight_distance: Optional[float] = None,
    weight_transshipments: Optional[float] = None
) -> List[RouteCandidate]:
    """
    Calculates Cost, Speed, and Balanced composite scores for all candidate routes.
    Computes delta and percentage differences against lane extremes.
    """
    if matched_df.empty:
        return []

    w_cost = weight_cost if weight_cost is not None else settings.WEIGHT_COST
    w_transit = weight_transit if weight_transit is not None else settings.WEIGHT_TRANSIT
    w_dist = weight_distance if weight_distance is not None else settings.WEIGHT_DISTANCE
    w_trans = weight_transshipments if weight_transshipments is not None else settings.WEIGHT_TRANSSHIPMENTS

    df = matched_df.copy()

    # Ensure types
    df["base_freight_usd"] = df["base_freight_usd"].astype(float)
    df["transit_days"] = df["transit_days"].astype(float)
    df["distance_nm"] = df["distance_nm"].astype(float)
    df["transshipments"] = df["transshipments"].astype(int)

    # Inverted component scores (0.0 to 1.0, where 1.0 is best)
    inv_cost = min_max_normalize_inverted(df["base_freight_usd"])
    inv_transit = min_max_normalize_inverted(df["transit_days"])
    inv_dist = min_max_normalize_inverted(df["distance_nm"])
    inv_trans = min_max_normalize_inverted(df["transshipments"])

    # Score on 0 to 100 scale
    df["cost_score"] = (inv_cost * 100.0).round(1)
    df["speed_score"] = (inv_transit * 100.0).round(1)
    df["balanced_score"] = (
        100.0 * (
            w_cost * inv_cost +
            w_transit * inv_transit +
            w_dist * inv_dist +
            w_trans * inv_trans
        )
    ).round(1)

    # Benchmarks for delta calculations
    min_freight = df["base_freight_usd"].min()
    min_transit = df["transit_days"].min()

    candidates: List[RouteCandidate] = []
    for _, row in df.iterrows():
        freight = float(row["base_freight_usd"])
        transit = float(row["transit_days"])
        diff_cheapest = round(freight - min_freight, 2)
        diff_fastest = round(transit - min_transit, 1)
        pct_cheapest = round((diff_cheapest / min_freight) * 100.0, 1) if min_freight > 0 else 0.0
        pct_fastest = round((diff_fastest / min_transit) * 100.0, 1) if min_transit > 0 else 0.0

        candidate = RouteCandidate(
            route_id=str(row["route_id"]),
            origin=str(row["origin"]),
            destination=str(row["destination"]),
            distance_nm=float(row["distance_nm"]),
            transit_days=transit,
            transshipments=int(row["transshipments"]),
            route_type=str(row["route_type"]),
            base_freight_usd=freight,
            cost_score=float(row["cost_score"]),
            speed_score=float(row["speed_score"]),
            balanced_score=float(row["balanced_score"]),
            diff_cheapest_usd=diff_cheapest,
            diff_fastest_days=diff_fastest,
            pct_cheapest_diff=pct_cheapest,
            pct_fastest_diff=pct_fastest
        )
        candidates.append(candidate)

    return candidates

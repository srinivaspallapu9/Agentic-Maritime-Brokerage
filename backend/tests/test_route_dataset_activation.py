import pytest
import pandas as pd
from app.agents.route_agent.matcher import normalize_port_name, match_routes
from app.agents.route_agent.schemas import RouteOptimizationRequest, OptimizationPriority
from app.agents.route_agent.agent import RouteOptimizationAgent, NoRouteFoundException
from app.agents.route_agent.loader import RouteDatasetLoader


def test_coordinate_to_canonical_port_resolution():
    # Decimal lat/lon and lon/lat pairs
    assert normalize_port_name("13.08, 80.27") == "Chennai"
    assert normalize_port_name("80.27, 13.08") == "Chennai"
    assert normalize_port_name("1.29, 103.82") == "Singapore"
    assert normalize_port_name("103.82, 1.29") == "Singapore"
    assert normalize_port_name("51.92, 4.48") == "Rotterdam"
    assert normalize_port_name("4.48, 51.92") == "Rotterdam"

    # DMS formats
    assert normalize_port_name("13°05'N, 80°17'E") == "Chennai"
    assert normalize_port_name("1°17'N, 103°51'E") == "Singapore"
    assert normalize_port_name("51°55'N, 04°29'E") == "Rotterdam"

    # UN/LOCODE mapping
    assert normalize_port_name("INMAA") == "Chennai"
    assert normalize_port_name("SGSIN") == "Singapore"
    assert normalize_port_name("NLRTM") == "Rotterdam"

    # Text case-insensitive
    assert normalize_port_name("chennai") == "Chennai"
    assert normalize_port_name("SINGAPORE") == "Singapore"


def test_r108_r111_retrieval_and_evaluation():
    loader = RouteDatasetLoader.get_instance()
    df = loader.get_dataframe()
    assert len(df) >= 1000, f"Expected active v2 dataset with >=1000 records, got {len(df)}"

    req = RouteOptimizationRequest(
        origin="Chennai",
        destination="Singapore",
        container_quantity=1,
        priority=OptimizationPriority.BALANCED,
    )
    result = RouteOptimizationAgent.optimize_route(req)

    assert result.total_candidates_found == 4
    candidate_ids = {c.route_id for c in result.candidates}
    assert candidate_ids == {"R108", "R109", "R110", "R111"}

    # Exact expected winners
    assert result.cheapest_route.route_id == "R110"
    assert result.cheapest_route.base_freight_usd == 660.0

    assert result.fastest_route.route_id == "R108"
    assert result.fastest_route.transit_days == 4.6

    assert result.balanced_route.route_id == "R109"
    assert result.balanced_route.balanced_score == 60.6


def test_reverse_direction_corridor_evaluation():
    req = RouteOptimizationRequest(
        origin="Singapore",
        destination="Chennai",
        container_quantity=1,
        priority=OptimizationPriority.BALANCED,
    )
    result = RouteOptimizationAgent.optimize_route(req)
    assert result.total_candidates_found > 0
    assert result.origin == "Singapore"
    assert result.destination == "Chennai"
    assert result.cheapest_route is not None
    assert result.fastest_route is not None


def test_active_versus_superseded_dataset_isolation():
    # Synthetic test to verify that superseded records from another dataset version cannot leak
    v1_records = pd.DataFrame([
        {
            "route_id": "V1_OLD_01",
            "origin": "Chennai",
            "destination": "Singapore",
            "distance_nm": 9999.0,
            "transit_days": 99.0,
            "transshipments": 5,
            "route_type": "Transshipment",
            "base_freight_usd": 9999.0,
        }
    ])
    v2_records = pd.DataFrame([
        {
            "route_id": "R108",
            "origin": "Chennai",
            "destination": "Singapore",
            "distance_nm": 1617.0,
            "transit_days": 4.6,
            "transshipments": 0,
            "route_type": "Direct",
            "base_freight_usd": 855.0,
        }
    ])

    loader = RouteDatasetLoader()
    # Activate v1
    loader.set_dataframe(v1_records, version="v1", dataset_id="ds-v1")
    matched_v1 = match_routes(loader.get_dataframe(), "Chennai", "Singapore")
    assert len(matched_v1) == 1
    assert matched_v1.iloc[0]["route_id"] == "V1_OLD_01"

    # Transactionally activate v2
    loader.set_dataframe(v2_records, version="v2", dataset_id="ds-v2")
    matched_v2 = match_routes(loader.get_dataframe(), "Chennai", "Singapore")
    assert len(matched_v2) == 1
    assert matched_v2.iloc[0]["route_id"] == "R108"
    # Ensure v1 records did not leak into v2 query
    assert "V1_OLD_01" not in matched_v2["route_id"].values


def test_unknown_corridor_behavior():
    req = RouteOptimizationRequest(
        origin="Chennai",
        destination="Reykjavik",
        container_quantity=1,
    )
    with pytest.raises(NoRouteFoundException):
        RouteOptimizationAgent.optimize_route(req)

import pytest
import pandas as pd
from pathlib import Path
from app.agents.route_agent.validator import validate_route_dataframe
from app.agents.route_agent.matcher import normalize_port_name, match_routes
from app.agents.route_agent.scorer import min_max_normalize_inverted, score_and_rank_candidates
from app.agents.route_agent.ranker import rank_candidates
from app.agents.route_agent.explainer import generate_recommendation_explanation
from app.agents.route_agent.agent import RouteOptimizationAgent
from app.agents.route_agent.schemas import RouteOptimizationRequest, RouteCandidate, OptimizationPriority


def test_validate_route_dataframe_valid():
    df = pd.DataFrame([
        {
            "route_id": "R001",
            "origin": "Chennai",
            "destination": "Rotterdam",
            "distance_nm": 6500.0,
            "transit_days": 22.0,
            "transshipments": 0,
            "route_type": "Direct",
            "base_freight_usd": 1850.0,
        },
        {
            "route_id": "R002",
            "origin": "Chennai",
            "destination": "Rotterdam",
            "distance_nm": 7100.0,
            "transit_days": 28.0,
            "transshipments": 1,
            "route_type": "Transshipment",
            "base_freight_usd": 1450.0,
        },
    ])
    is_valid, errors, stats = validate_route_dataframe(df)
    assert is_valid is True
    assert len(errors) == 0
    assert stats["valid_records"] == 2


def test_validate_route_dataframe_invalid_transshipment():
    df = pd.DataFrame([
        {
            "route_id": "R_FAIL",
            "origin": "Chennai",
            "destination": "Rotterdam",
            "distance_nm": 6500.0,
            "transit_days": 22.0,
            "transshipments": 2,  # Direct but has 2 transshipments!
            "route_type": "Direct",
            "base_freight_usd": 1850.0,
        }
    ])
    is_valid, errors, stats = validate_route_dataframe(df)
    assert is_valid is False
    assert any("Direct route must have 0 transshipments" in e for e in errors)


def test_validate_route_dataframe_negative_distance():
    df = pd.DataFrame([
        {
            "route_id": "R_NEG",
            "origin": "Chennai",
            "destination": "Rotterdam",
            "distance_nm": -100.0,
            "transit_days": 22.0,
            "transshipments": 0,
            "route_type": "Direct",
            "base_freight_usd": 1850.0,
        }
    ])
    is_valid, errors, stats = validate_route_dataframe(df)
    assert is_valid is False
    assert any("distance_nm must be positive" in e for e in errors)


def test_normalize_port_name():
    assert normalize_port_name("  chennai  ") == "Chennai"
    assert normalize_port_name("ROTTERDAM") == "Rotterdam"
    assert normalize_port_name("Port Klang") == "Port Klang"


def test_min_max_normalize_inverted_zero_division():
    s = pd.Series([1500.0, 1500.0, 1500.0])
    normalized = min_max_normalize_inverted(s)
    # When all equal, returns 1.0 (inverted perfect score)
    assert all(val == 1.0 for val in normalized)


def test_scorer_and_ranker():
    df = pd.DataFrame([
        {
            "route_id": "R1",
            "origin": "Chennai",
            "destination": "Rotterdam",
            "distance_nm": 6500.0,
            "transit_days": 20.0,
            "transshipments": 0,
            "route_type": "Direct",
            "base_freight_usd": 2000.0,
        },
        {
            "route_id": "R2",
            "origin": "Chennai",
            "destination": "Rotterdam",
            "distance_nm": 7200.0,
            "transit_days": 30.0,
            "transshipments": 1,
            "route_type": "Transshipment",
            "base_freight_usd": 1200.0,
        },
    ])
    candidates = score_and_rank_candidates(df)
    cheapest, fastest, balanced, ranked = rank_candidates(candidates, OptimizationPriority.BALANCED)

    assert len(ranked) == 2
    assert cheapest.route_id == "R2"
    assert fastest.route_id == "R1"
    assert fastest.transit_days == 20.0
    assert cheapest.base_freight_usd == 1200.0


def test_chennai_rotterdam_balanced_scores_match_route_data():
    dataset_path = Path(__file__).parents[1] / "app" / "datasets" / "route.csv"
    route_df = pd.read_csv(dataset_path)
    matched_df = match_routes(route_df, "Chennai", "Rotterdam")

    candidates = score_and_rank_candidates(matched_df)
    scores_by_id = {candidate.route_id: candidate.balanced_score for candidate in candidates}

    assert set(scores_by_id) == {"R001", "R002", "R003", "R004"}

    weights = {
        "base_freight_usd": 0.40,
        "transit_days": 0.35,
        "distance_nm": 0.15,
        "transshipments": 0.10,
    }
    expected_scores = {}
    for _, route in matched_df.iterrows():
        score = 0.0
        for attribute, weight in weights.items():
            minimum = matched_df[attribute].min()
            maximum = matched_df[attribute].max()
            normalized = (
                0.0 if maximum == minimum
                else (route[attribute] - minimum) / (maximum - minimum)
            )
            score += weight * (1.0 - normalized)
        expected_scores[route["route_id"]] = 100.0 * score

    for route_id, expected_score in expected_scores.items():
        assert scores_by_id[route_id] == pytest.approx(expected_score, abs=0.05)

    cheapest, fastest, balanced, _ = rank_candidates(candidates, OptimizationPriority.BALANCED)
    assert cheapest.route_id == min(candidates, key=lambda route: route.base_freight_usd).route_id
    assert fastest.route_id == min(candidates, key=lambda route: route.transit_days).route_id
    assert balanced.route_id == max(candidates, key=lambda route: route.balanced_score).route_id

    request = RouteOptimizationRequest(
        origin="Chennai",
        destination="Rotterdam",
        priority=OptimizationPriority.BALANCED,
    )
    result = RouteOptimizationAgent().optimize(request, custom_df=route_df)
    expected_ranking = sorted(expected_scores.items(), key=lambda item: item[1], reverse=True)
    assert result.selected_route.route_id == expected_ranking[0][0]
    assert result.selected_route.route_id == balanced.route_id
    assert f"{expected_ranking[0][1]:.1f}/100" in result.explanation
    assert expected_ranking[1][0] in result.explanation
    assert f"{expected_ranking[1][1]:.1f}/100" in result.explanation


@pytest.mark.parametrize(
    ("priority", "leader"),
    [
        (OptimizationPriority.COST, "cheapest_route"),
        (OptimizationPriority.SPEED, "fastest_route"),
    ],
)
def test_cost_and_speed_selection_remain_independent(priority, leader):
    dataset_path = Path(__file__).parents[1] / "app" / "datasets" / "route.csv"
    route_df = pd.read_csv(dataset_path)
    request = RouteOptimizationRequest(
        origin="Chennai",
        destination="Rotterdam",
        priority=priority,
    )

    result = RouteOptimizationAgent().optimize(request, custom_df=route_df)

    assert result.selected_route.route_id == getattr(result, leader).route_id


def test_route_optimization_agent_full():
    req = RouteOptimizationRequest(
        origin="chennai",
        destination="rotterdam",
        container_quantity=3,
        priority=OptimizationPriority.BALANCED,
    )
    result = RouteOptimizationAgent.optimize_route(req)

    assert result.total_candidates_found >= 1
    assert result.cheapest_route is not None
    assert result.fastest_route is not None
    assert result.balanced_route is not None
    assert len(result.trade_off_explanation) > 0
    assert result.cheapest_route.estimated_total_usd == result.cheapest_route.base_freight_usd * 3

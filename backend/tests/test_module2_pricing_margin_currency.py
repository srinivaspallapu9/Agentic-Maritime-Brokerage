from decimal import Decimal
from unittest.mock import patch, MagicMock
import pandas as pd
import pytest

from app.agents.route_agent.loader import RouteDatasetLoader
from app.agents.pricing_agent import (
    PricingIntelligenceAgent,
    PricingRequest,
    PricingStatus,
    validate_pricing_dataframe,
)
from app.agents.margin_agent import (
    MarginOptimizationAgent,
    MarginRequest,
    MarginPolicyConfig,
    MarginStatus,
)
from app.services.currency_service import CurrencyService


def test_pricing_agent_r001_exact_calculation():
    """
    R001 specification:
      Base freight = 1850
      Fuel = 100
      Port = 75
      Risk = 50
      Demand = 1.00
      Expected operating cost = $2,075.00
    """
    req = PricingRequest(
        route_id="R001",
        origin="Chennai",
        destination="Rotterdam",
        cargo_weight_kg=12000.0,
        container_quantity=1,
    )
    res = PricingIntelligenceAgent.evaluate_pricing(req)
    assert res.pricing_status == PricingStatus.SUCCESS
    assert res.pricing_id == "P001"
    assert res.base_freight_usd == Decimal("1850") or res.base_freight_usd == Decimal("1850.0")
    assert res.subtotal_usd == Decimal("2075.00")
    assert res.adjusted_operating_cost_usd == Decimal("2075.00")
    assert res.target_margin_percent == Decimal("15") or res.target_margin_percent == Decimal("15.00")
    assert "WEIGHT_RECORDED_NO_WEIGHT_PRICING" in res.weight_validation_status


def test_pricing_agent_demand_factor_r002_and_r003():
    """
    Verifies R002 (0.95 demand factor) and R003 (1.05 demand factor)
    using actual base freight from the active routes dataset.
    """
    routes_df = RouteDatasetLoader.get_dataset()
    r002_base = Decimal(str(routes_df[routes_df["route_id"] == "R002"].iloc[0]["base_freight_usd"]))
    r003_base = Decimal(str(routes_df[routes_df["route_id"] == "R003"].iloc[0]["base_freight_usd"]))

    res_002 = PricingIntelligenceAgent.evaluate_pricing(
        PricingRequest(route_id="R002", origin="Chennai", destination="Rotterdam", cargo_weight_kg=5000.0)
    )
    expected_002 = ((r002_base + Decimal("110") + Decimal("80") + Decimal("60")) * Decimal("0.95")).quantize(Decimal("0.01"))
    assert res_002.pricing_status == PricingStatus.SUCCESS
    assert res_002.demand_factor == Decimal("0.95") or res_002.demand_factor == Decimal("0.9500")
    assert res_002.adjusted_operating_cost_usd == expected_002

    res_003 = PricingIntelligenceAgent.evaluate_pricing(
        PricingRequest(route_id="R003", origin="Chennai", destination="Rotterdam", cargo_weight_kg=5000.0)
    )
    expected_003 = ((r003_base + Decimal("105") + Decimal("70") + Decimal("55")) * Decimal("1.05")).quantize(Decimal("0.01"))
    assert res_003.pricing_status == PricingStatus.SUCCESS
    assert res_003.demand_factor == Decimal("1.05") or res_003.demand_factor == Decimal("1.0500")
    assert res_003.adjusted_operating_cost_usd == expected_003


def test_margin_agent_exact_true_margin_formula():
    """
    Operating cost = 2075
    Target margin = 15%
    Selling Price = 2075 / (1 - 0.15) = $2,441.18
    Profit = $366.18
    Actual Margin ~ 15.00%
    """
    req = MarginRequest(
        route_id="R001",
        pricing_id="P001",
        adjusted_operating_cost_usd=Decimal("2075.00"),
        target_margin_percent=Decimal("15"),
        container_quantity=1,
        policy=MarginPolicyConfig(min_margin_percent=Decimal("5.00"), max_margin_percent=Decimal("60.00")),
    )
    res = MarginOptimizationAgent.optimize_margin(req)
    assert res.margin_status == MarginStatus.SUCCESS
    assert res.recommended_selling_price_usd == Decimal("2441.18")
    assert res.expected_profit_usd == Decimal("366.18")
    assert res.actual_margin_percent == Decimal("15.00")


def test_margin_agent_blocks_invalid_and_policy_violating_margins():
    # >= 100% margin must fail
    res_100 = MarginOptimizationAgent.optimize_margin(
        MarginRequest(
            route_id="R001",
            adjusted_operating_cost_usd=Decimal("2075.00"),
            target_margin_percent=Decimal("100"),
        )
    )
    assert res_100.margin_status == MarginStatus.INVALID_MARGIN

    # Below admin minimum margin policy must fail cleanly instead of silently issuing quote
    res_low = MarginOptimizationAgent.optimize_margin(
        MarginRequest(
            route_id="R001",
            adjusted_operating_cost_usd=Decimal("2075.00"),
            target_margin_percent=Decimal("3"),
            policy=MarginPolicyConfig(min_margin_percent=Decimal("5.00")),
        )
    )
    assert res_low.margin_status == MarginStatus.BELOW_MINIMUM_MARGIN


def test_currency_service_decimal_conversion_and_mocked_provider():
    """
    USD selling price = 2441.18
    Illustrative USD-to-INR rate = 90
    Expected INR amount = 219706.20
    """
    CurrencyService.clear_cache()
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "result": "success",
        "rates": {"USD": 1, "INR": 90, "EUR": 0.92},
    }
    mock_response.raise_for_status.return_value = None

    with patch("app.services.currency_service.httpx.get", return_value=mock_response) as mock_get:
        fx = CurrencyService.convert_usd_amount(Decimal("2441.18"), target_currency="INR")
        assert fx.base_currency == "USD"
        assert fx.display_currency == "INR"
        assert fx.original_amount == Decimal("2441.18")
        assert fx.exchange_rate == Decimal("90.000000")
        assert fx.converted_amount == Decimal("219706.20")
        assert fx.formatted_amount == "₹219,706.20"
        assert fx.is_fallback_usd is False
        assert fx.fx_data_status == "LIVE_PROVIDER"
        assert mock_get.call_count == 1

        fx_cached = CurrencyService.convert_usd_amount(Decimal("2441.18"), target_currency="INR")
        assert fx_cached.fx_data_status == "CACHED_PROVIDER"
        assert mock_get.call_count == 1

    # Verify fallback to USD when external FX provider fails and cache is cleared
    CurrencyService.clear_cache()
    with patch("app.services.currency_service.httpx.get", side_effect=TimeoutError("FX timeout")):
        fx_fallback = CurrencyService.convert_usd_amount(Decimal("2441.18"), target_currency="INR")
        assert fx_fallback.display_currency == "USD"
        assert fx_fallback.converted_amount == Decimal("2441.18")
        assert fx_fallback.is_fallback_usd is True
        assert fx_fallback.fx_data_status == "USD_FALLBACK"


def test_pricing_weight_validation_with_verified_limit():
    # Without verified limit: retains metadata cleanly
    ok_res = PricingIntelligenceAgent.evaluate_pricing(
        PricingRequest(
            route_id="R001",
            origin="Chennai",
            destination="Rotterdam",
            cargo_weight_kg=18000.0,
            container_quantity=1,
        )
    )
    assert ok_res.pricing_status == PricingStatus.SUCCESS

    # With verified limit enforced: exceeding blocks pricing
    fail_res = PricingIntelligenceAgent.evaluate_pricing(
        PricingRequest(
            route_id="R001",
            origin="Chennai",
            destination="Rotterdam",
            cargo_weight_kg=30000.0,
            container_quantity=1,
            verified_max_weight_per_container_kg=28000.0,
        )
    )
    assert fail_res.pricing_status == PricingStatus.WEIGHT_VALIDATION_FAILED


def test_pricing_dataset_validation_rejects_duplicates_and_missing_routes():
    bad_df = pd.DataFrame([
        {
            "pricing_id": "P901",
            "route_id": "R001",
            "fuel_surcharge_usd": 100,
            "port_charge_usd": 75,
            "demand_factor": 1.0,
            "risk_surcharge_usd": 50,
            "target_margin_percent": 15,
        },
        {
            "pricing_id": "P902",
            "route_id": "R001",  # Duplicate route_id
            "fuel_surcharge_usd": 100,
            "port_charge_usd": 75,
            "demand_factor": 1.0,
            "risk_surcharge_usd": 50,
            "target_margin_percent": 15,
        },
        {
            "pricing_id": "P903",
            "route_id": "R_NONEXISTENT",
            "fuel_surcharge_usd": 100,
            "port_charge_usd": 75,
            "demand_factor": 0,  # invalid demand_factor
            "risk_surcharge_usd": 50,
            "target_margin_percent": 100,  # invalid margin >= 100
        },
    ])
    is_valid, errors, stats = validate_pricing_dataframe(bad_df, valid_route_ids={"R001"})
    assert is_valid is False
    assert stats["missing_route_references"] == ["R_NONEXISTENT"]
    assert any("Duplicate pricing record" in e for e in errors)


def test_end_to_end_quotation_rbac_and_missing_pricing_blocking(client):
    # Login customer & admin
    cust_login = client.post("/api/v1/auth/login", json={"email": "customer@demo.com", "password": "CustomerPass123!"})
    assert cust_login.status_code == 200
    cust_headers = {"Authorization": f"Bearer {cust_login.json()['access_token']}"}

    admin_login = client.post("/api/v1/auth/login", json={"email": "admin@freightquote.ai", "password": "AdminPass123!"})
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    # Customer cannot access admin pricing or financial breakdown
    assert client.get("/api/v1/admin/pricing", headers=cust_headers).status_code == 403
    assert client.get("/api/v1/admin/margin-policy", headers=cust_headers).status_code == 403

    # Create shipment for Chennai -> Rotterdam (R001 has pricing P001)
    ship_res = client.post(
        "/api/v1/customer/shipments",
        json={
            "origin": "Chennai",
            "destination": "Rotterdam",
            "cargo_type": "Industrial Machinery",
            "container_type": "20FT Standard",
            "container_quantity": 1,
            "cargo_weight": 15000.0,
            "priority": "BALANCED",
        },
        headers=cust_headers,
    )
    assert ship_res.status_code == 201
    shipment_id = ship_res.json()["id"]

    # Generate quotation via Module 2 endpoint with mocked INR exchange rate = 90
    CurrencyService.clear_cache()
    mock_fx = MagicMock()
    mock_fx.json.return_value = {"rates": {"USD": 1, "INR": 90}}
    mock_fx.raise_for_status.return_value = None

    with patch("app.services.currency_service.httpx.get", return_value=mock_fx):
        gen_res = client.post(
            "/api/v1/customer/quotations/generate",
            json={
                "shipment_id": shipment_id,
                "selected_route_id": "R001",
                "strategy_used": "BALANCED",
                "target_currency": "INR",
            },
            headers=cust_headers,
        )
    assert gen_res.status_code == 201
    c_quote = gen_res.json()

    # Customer sees selling price + INR conversion, NEVER internal cost/margin/profit
    assert c_quote["estimated_total_usd"] == 2441.18
    assert c_quote["display_currency"] == "INR"
    assert c_quote["converted_amount"] == 219706.20
    assert c_quote["original_amount"] == 2441.18
    for secret_field in [
        "base_freight_usd",
        "fuel_surcharge_usd",
        "port_charge_usd",
        "risk_surcharge_usd",
        "demand_factor",
        "operating_cost_usd",
        "target_margin_percent",
        "actual_margin_percent",
        "expected_profit_usd",
    ]:
        assert secret_field not in c_quote

    # Customer cannot view admin financial breakdown endpoint
    assert client.get(
        f"/api/v1/admin/quotations/{c_quote['id']}/financial-breakdown",
        headers=cust_headers,
    ).status_code == 403

    # Admin sees full financial breakdown in USD
    admin_bd = client.get(
        f"/api/v1/admin/quotations/{c_quote['id']}/financial-breakdown",
        headers=admin_headers,
    )
    assert admin_bd.status_code == 200
    bd = admin_bd.json()
    assert bd["operating_cost_usd"] == 2075.0
    assert bd["target_margin_percent"] == 15.0
    assert bd["actual_margin_percent"] == 15.0
    assert bd["selling_price_usd"] == 2441.18
    assert bd["expected_profit_usd"] == 366.18
    assert bd["converted_amount"] == 219706.20

    # Accept quotation locks snapshot
    accept_res = client.post(f"/api/v1/customer/quotations/{c_quote['id']}/accept", headers=cust_headers)
    assert accept_res.status_code == 200
    assert accept_res.json()["status"] == "ACCEPTED"
    assert accept_res.json()["is_snapshot_locked"] is True

    # Deactivating a pricing record (e.g. EST-R108) cleanly blocks quotation generation without modifying shipment state
    ship_no_price = client.post(
        "/api/v1/customer/shipments",
        json={
            "origin": "Chennai",
            "destination": "Singapore",
            "cargo_type": "General Merchandise",
            "container_type": "20FT Standard",
            "container_quantity": 1,
            "cargo_weight": 10000.0,
            "priority": "BALANCED",
        },
        headers=cust_headers,
    )
    assert ship_no_price.status_code == 201
    shipment_no_price_id = ship_no_price.json()["id"]

    deactivate_res = client.put(
        "/api/v1/admin/pricing/EST-R108",
        json={"is_active": False},
        headers=admin_headers,
    )
    assert deactivate_res.status_code == 200
    try:
        blocked_res = client.post(
            "/api/v1/customer/quotations/generate",
            json={
                "shipment_id": shipment_no_price_id,
                "selected_route_id": "R108",
                "strategy_used": "BALANCED",
                "expected_origin": "Chennai",
                "expected_destination": "Singapore",
            },
            headers=cust_headers,
        )
        assert blocked_res.status_code == 422
        assert "INSUFFICIENT_PRICING_DATA" in blocked_res.json()["detail"]

        # Failed quote leaves shipment PENDING
        ship_after_fail = client.get(f"/api/v1/customer/shipments/{shipment_no_price_id}", headers=cust_headers)
        assert ship_after_fail.status_code == 200
        assert ship_after_fail.json()["status"] == "PENDING"
    finally:
        restore_res = client.put(
            "/api/v1/admin/pricing/EST-R108",
            json={"is_active": True},
            headers=admin_headers,
        )
        assert restore_res.status_code == 200

import re
import zlib
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import patch, MagicMock
import pandas as pd

from app.utils.pdf import generate_quotation_pdf
from app.services.currency_service import CurrencyService
from app.services.pricing_service import PricingService
from app.agents.pricing_agent.pricing_validator import validate_pricing_dataframe
from app.models.pricing import MarginPolicy


def _extract_pdf_text(pdf_bytes: bytes) -> str:
    """Decompresses FlateDecode ReportLab PDF streams and returns combined readable text."""
    chunks = []
    for match in re.finditer(rb"stream[\r\n]+(.*?)[\r\n]+endstream", pdf_bytes, re.DOTALL):
        raw_stream = match.group(1)
        try:
            decoded = zlib.decompress(raw_stream).decode("latin-1", errors="ignore")
        except zlib.error:
            decoded = raw_stream.decode("latin-1", errors="ignore")
        chunks.append(decoded)
    # Extract string literals inside PDF text operators like (text) Tj or [(text)] TJ
    combined = "\n".join(chunks)
    literals = re.findall(r"\(([^()\\]*(?:\\.[^()\\]*)*)\)", combined)
    if literals:
        return " ".join(literals)
    return combined


def test_corridor_evaluation_chennai_singapore_and_version_safety(client):
    cust_login = client.post(
        "/api/v1/auth/login",
        json={"email": "customer@demo.com", "password": "CustomerPass123!"},
    )
    assert cust_login.status_code == 200
    cust_headers = {"Authorization": f"Bearer {cust_login.json()['access_token']}"}

    # Verify Chennai -> Singapore returns R108-R111 from active dataset v2 with verified coords
    opt_res = client.post(
        "/api/v1/routes/optimize",
        json={
            "origin": "Chennai",
            "destination": "Singapore",
            "container_quantity": 1,
            "priority_preference": "BALANCED",
        },
        headers=cust_headers,
    )
    assert opt_res.status_code == 200
    body = opt_res.json()
    assert body["dataset_version"] == "v2"
    candidate_ids = {r["route_id"] for r in body["all_candidates"]}
    assert {"R108", "R109", "R110", "R111"}.issubset(candidate_ids)
    assert body["cheapest_route"]["route_id"] == "R110"
    assert body["fastest_route"]["route_id"] == "R108"
    assert body["origin_coords"] is not None
    assert body["destination_coords"] is not None
    assert body["has_verified_intermediate_stops"] is False
    assert body["geometry_status"] == "ENDPOINT_COORDS_ONLY"

    # Create shipment for Chennai -> Singapore
    ship_res = client.post(
        "/api/v1/customer/shipments",
        json={
            "origin": "Chennai",
            "destination": "Singapore",
            "cargo_type": "Auto Components",
            "container_type": "20FT Standard",
            "container_quantity": 1,
            "cargo_weight": 11500.0,
            "priority": "BALANCED",
        },
        headers=cust_headers,
    )
    assert ship_res.status_code == 201
    shipment_id = ship_res.json()["id"]

    # Stale candidate R001 (from Chennai -> Rotterdam) must fail with candidate IDs listed
    bad_route = client.post(
        "/api/v1/customer/quotations/generate",
        json={
            "shipment_id": shipment_id,
            "selected_route_id": "R001",
            "strategy_used": "BALANCED",
            "expected_origin": "Chennai",
            "expected_destination": "Singapore",
        },
        headers=cust_headers,
    )
    assert bad_route.status_code == 422
    detail = bad_route.json()["detail"]
    assert "R108" in detail and "R110" in detail

    # Shipment remains PENDING after failed quotation
    ship_check = client.get(f"/api/v1/customer/shipments/{shipment_id}", headers=cust_headers)
    assert ship_check.status_code == 200
    assert ship_check.json()["status"] == "PENDING"

    # Expected lane mismatch (e.g. user changed frontend inputs without updating shipment) returns 422
    lane_mismatch = client.post(
        "/api/v1/customer/quotations/generate",
        json={
            "shipment_id": shipment_id,
            "selected_route_id": "R108",
            "strategy_used": "BALANCED",
            "expected_origin": "Mumbai",
            "expected_destination": "Rotterdam",
        },
        headers=cust_headers,
    )
    assert lane_mismatch.status_code == 422
    assert "mismatch" in lane_mismatch.json()["detail"].lower()

    # Stale dataset version mismatch returns 409 Conflict
    version_mismatch = client.post(
        "/api/v1/customer/quotations/generate",
        json={
            "shipment_id": shipment_id,
            "selected_route_id": "R108",
            "strategy_used": "BALANCED",
            "expected_dataset_version": "v1",
        },
        headers=cust_headers,
    )
    assert version_mismatch.status_code == 409

    # Valid R108 matches EST-R108 pricing and creates quote
    CurrencyService.clear_cache()
    mock_fx = MagicMock()
    mock_fx.json.return_value = {"rates": {"USD": 1, "INR": 86.5}}
    mock_fx.raise_for_status.return_value = None
    with patch("app.services.currency_service.httpx.get", return_value=mock_fx):
        ok_quote = client.post(
            "/api/v1/customer/quotations/generate",
            json={
                "shipment_id": shipment_id,
                "selected_route_id": "R108",
                "strategy_used": "SPEED",
                "expected_origin": "Chennai",
                "expected_destination": "Singapore",
                "expected_dataset_version": body["dataset_version"],
                "target_currency": "INR",
            },
            headers=cust_headers,
        )
    assert ok_quote.status_code == 201
    q_data = ok_quote.json()
    assert q_data["selected_route_id"] == "R108"
    assert q_data["fx_data_status"] == "LIVE_PROVIDER"

    # Port coordinates catalog endpoint returns verified coordinates
    coords_res = client.get("/api/v1/routes/ports/coordinates")
    assert coords_res.status_code == 200
    coords_payload = coords_res.json()
    assert "Chennai" in coords_payload and "Singapore" in coords_payload
    assert coords_payload["Chennai"]["verified"] is True


def test_full_1025_pricing_coverage_and_validation_endpoints(client):
    cust_login = client.post(
        "/api/v1/auth/login",
        json={"email": "customer@demo.com", "password": "CustomerPass123!"},
    )
    cust_headers = {"Authorization": f"Bearer {cust_login.json()['access_token']}"}
    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@freightquote.ai", "password": "AdminPass123!"},
    )
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    # Customer cannot access pricing directory
    assert client.get("/api/v1/admin/pricing/directory", headers=cust_headers).status_code == 403

    # Full 1,025 integrity check
    val_res = client.get("/api/v1/admin/pricing/validate", headers=admin_headers)
    assert val_res.status_code == 200
    report = val_res.json()
    assert report["total_active_routes"] == 1025
    assert report["active_pricing_records"] == 1025
    assert report["verified_pricing_records"] == 10
    assert report["estimated_pricing_records"] == 1015
    assert report["coverage_percent"] == 100.0
    assert report["routes_missing_pricing"] == []
    assert report["is_healthy"] is True

    # Directory pagination & filters distinguish verified vs estimated tariffs
    ver_res = client.get(
        "/api/v1/admin/pricing/directory?pricing_source=VERIFIED_TARIFF&page_size=25",
        headers=admin_headers,
    )
    assert ver_res.status_code == 200
    assert ver_res.json()["total"] == 10

    est_res = client.get(
        "/api/v1/admin/pricing/directory?search=R108",
        headers=admin_headers,
    )
    assert est_res.status_code == 200
    items = est_res.json()["items"]
    assert len(items) == 1
    assert items[0]["pricing_id"] == "EST-R108"
    assert items[0]["pricing_source"] == "REFERENCE_ESTIMATE"
    assert items[0]["is_estimated"] is True

    # Sync idempotency does not create duplicates
    sync_res = client.post("/api/v1/admin/pricing/sync-coverage", headers=admin_headers)
    assert sync_res.status_code == 200
    assert sync_res.json()["created"] == 0

    # Insufficient route parameters fail clean estimation instead of fabricating pricing
    policy = MarginPolicy(
        policy_name="TEST",
        min_margin_percent=Decimal("5.00"),
        max_margin_percent=Decimal("60.00"),
        est_fuel_per_nm=Decimal("0.01150"),
        est_base_port_usd=Decimal("65.00"),
        est_transshipment_port_usd=Decimal("5.00"),
        est_base_risk_usd=Decimal("45.00"),
        est_transshipment_risk_usd=Decimal("5.00"),
        est_default_demand_factor=Decimal("1.0000"),
        est_default_margin_percent=Decimal("15.00"),
    )
    est_vals, err_reason = PricingService.generate_reference_estimate_values(
        distance_nm=0.0,
        transshipments=1,
        base_freight_usd=1500.0,
        policy=policy,
    )
    assert est_vals is None
    assert err_reason is not None


def test_customer_pdf_complete_and_secure_and_supports_verified_stops(client):
    cust_login = client.post(
        "/api/v1/auth/login",
        json={"email": "customer@demo.com", "password": "CustomerPass123!"},
    )
    cust_headers = {"Authorization": f"Bearer {cust_login.json()['access_token']}"}

    ship_res = client.post(
        "/api/v1/customer/shipments",
        json={
            "origin": "Chennai",
            "destination": "Rotterdam",
            "cargo_type": "General Merchandise",
            "container_type": "20FT Standard",
            "container_quantity": 1,
            "cargo_weight": 12000.0,
            "priority": "BALANCED",
        },
        headers=cust_headers,
    )
    assert ship_res.status_code == 201
    shipment_id = ship_res.json()["id"]

    CurrencyService.clear_cache()
    mock_fx = MagicMock()
    mock_fx.json.return_value = {"rates": {"USD": 1, "INR": 90}}
    mock_fx.raise_for_status.return_value = None
    with patch("app.services.currency_service.httpx.get", return_value=mock_fx):
        quote_res = client.post(
            "/api/v1/customer/quotations/generate",
            json={
                "shipment_id": shipment_id,
                "selected_route_id": "R001",
                "strategy_used": "BALANCED",
                "target_currency": "INR",
            },
            headers=cust_headers,
        )
    assert quote_res.status_code == 201
    quote_id = quote_res.json()["id"]

    pdf_res = client.get(f"/api/v1/quotations/{quote_id}/pdf", headers=cust_headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF")

    text = _extract_pdf_text(pdf_res.content)
    assert "OFFICIAL FREIGHT QUOTATION" in text
    assert "Chennai" in text
    assert "Rotterdam" in text
    assert "General Merchandise" in text
    assert "20FT Standard" in text
    assert "12,000.0 kg" in text
    assert "R001" in text
    assert "2,441.18" in text
    assert "219,706.20" in text

    # Security: Customer PDF must NEVER leak internal operating cost, surcharges, margin, or profit
    for forbidden_secret in ["2,075.00", "366.18", "15.00%", "Fuel Surcharge", "Port Charge", "Risk Surcharge"]:
        assert forbidden_secret not in text

    # Direct PDF helper check with verified intermediate ports renders intermediate hub names
    multi_stop_pdf = generate_quotation_pdf(
        quotation_number="FQ-TEST-STOPS",
        created_at=datetime.now(timezone.utc),
        customer_name="Demo Customer",
        customer_email="customer@demo.com",
        company_name="Pacific Imports",
        origin="Chennai",
        destination="Rotterdam",
        cargo_type="Electronics",
        container_type="20FT Standard",
        container_quantity=1,
        total_weight_kg=12000.0,
        selected_route_id="R001",
        distance_nm=8650.0,
        transit_days=24.0,
        transshipments=1,
        route_type="Transshipment",
        base_freight_usd=1850.0,
        estimated_total_usd=2441.18,
        strategy_used="BALANCED",
        verified_intermediate_ports=["Colombo"],
        candidate_routes_summary=[
            {
                "route_id": "R001",
                "route_type": "Standard",
                "transit_days": 24.0,
                "distance_nm": 8650.0,
                "transshipments": 1,
                "route_score": 0.78,
                "is_selected": True,
            }
        ],
    )
    assert multi_stop_pdf.startswith(b"%PDF")
    stop_text = _extract_pdf_text(multi_stop_pdf)
    assert "Colombo" in stop_text


def test_shipment_vs_quotation_lifecycle_and_admin_dashboard(client):
    cust_login = client.post(
        "/api/v1/auth/login",
        json={"email": "customer@demo.com", "password": "CustomerPass123!"},
    )
    cust_headers = {"Authorization": f"Bearer {cust_login.json()['access_token']}"}
    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@freightquote.ai", "password": "AdminPass123!"},
    )
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    # 1. Create shipment -> PENDING
    s_res = client.post(
        "/api/v1/customer/shipments",
        json={
            "origin": "Chennai",
            "destination": "Rotterdam",
            "cargo_type": "Textiles",
            "container_type": "40FT HC",
            "container_quantity": 2,
            "cargo_weight": 21000.0,
            "priority": "COST",
        },
        headers=cust_headers,
    )
    assert s_res.status_code == 201
    sid = s_res.json()["id"]
    assert s_res.json()["status"] == "PENDING"

    # Cannot confirm booking before quote/acceptance
    premature = client.post(f"/api/v1/customer/shipments/{sid}/confirm-booking", headers=cust_headers)
    assert premature.status_code == 400

    # 2. Generate quote -> Shipment becomes QUOTED, Quotation is GENERATED
    q_res = client.post(
        "/api/v1/customer/quotations/generate",
        json={
            "shipment_id": sid,
            "selected_route_id": "R002",
            "strategy_used": "COST",
        },
        headers=cust_headers,
    )
    assert q_res.status_code == 201
    qid = q_res.json()["id"]
    assert q_res.json()["status"] == "GENERATED"

    s_after_quote = client.get(f"/api/v1/customer/shipments/{sid}", headers=cust_headers)
    assert s_after_quote.json()["status"] == "QUOTED"

    # 3. Accept quotation -> Quotation ACCEPTED & locked, Shipment remains QUOTED until booking confirmation
    acc_res = client.post(f"/api/v1/customer/quotations/{qid}/accept", headers=cust_headers)
    assert acc_res.status_code == 200
    assert acc_res.json()["status"] == "ACCEPTED"
    assert acc_res.json()["is_snapshot_locked"] is True

    s_after_accept = client.get(f"/api/v1/customer/shipments/{sid}", headers=cust_headers)
    assert s_after_accept.json()["status"] == "QUOTED"

    # 4. Confirm booking -> Shipment transitions to BOOKED
    book_res = client.post(f"/api/v1/customer/shipments/{sid}/confirm-booking", headers=cust_headers)
    assert book_res.status_code == 200
    assert book_res.json()["status"] == "BOOKED"

    # 5. Admin transitions BOOKED -> IN_TRANSIT -> DELIVERED
    t1 = client.put(f"/api/v1/admin/shipments/{sid}/status?new_status=IN_TRANSIT", headers=admin_headers)
    assert t1.status_code == 200
    assert t1.json()["status"] == "IN_TRANSIT"

    t2 = client.put(f"/api/v1/admin/shipments/{sid}/status?new_status=DELIVERED", headers=admin_headers)
    assert t2.status_code == 200
    assert t2.json()["status"] == "DELIVERED"

    # Invalid backward transition rejected
    t_bad = client.put(f"/api/v1/admin/shipments/{sid}/status?new_status=PENDING", headers=admin_headers)
    assert t_bad.status_code == 400

    # 6. Admin Dashboard separates shipment_breakdown and quotation_breakdown & supports date filter
    dash = client.get("/api/v1/admin/dashboard", headers=admin_headers)
    assert dash.status_code == 200
    d_body = dash.json()
    assert "shipment_breakdown" in d_body
    assert "quotation_breakdown" in d_body
    assert "PENDING" in d_body["shipment_breakdown"]
    assert "QUOTED" in d_body["shipment_breakdown"]
    assert "BOOKED" in d_body["shipment_breakdown"]
    assert "GENERATED" in d_body["quotation_breakdown"]
    assert "ACCEPTED" in d_body["quotation_breakdown"]
    assert d_body["pricing_coverage"]["coverage_percent"] == 100.0
    assert d_body["pricing_coverage"]["verified_pricing_records"] == 10
    assert d_body["pricing_coverage"]["estimated_pricing_records"] == 1015

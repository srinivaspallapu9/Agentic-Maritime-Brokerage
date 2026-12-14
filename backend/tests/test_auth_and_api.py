import pytest
from app.utils.pdf import generate_quotation_pdf
from datetime import datetime


def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "FreightQuote AI"
    assert data["active_routes_count"] >= 60


def test_auth_workflow(client):
    # 1. Signup customer
    unique_email = f"test_{datetime.utcnow().timestamp()}@logistics.com"
    signup_payload = {
        "email": unique_email,
        "password": "SecurePassword123!",
        "full_name": "Test Logistics Director",
        "company_name": "TransOcean Ltd",
        "phone_number": "+1-800-TEST",
        "country": "Germany",
    }
    signup_res = client.post("/api/v1/auth/signup", json=signup_payload)
    assert signup_res.status_code == 201
    user_data = signup_res.json()
    assert user_data["email"] == unique_email
    assert user_data["role"] == "CUSTOMER"

    # 2. Login customer
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": unique_email, "password": "SecurePassword123!"},
    )
    assert login_res.status_code == 200
    token_data = login_res.json()
    token = token_data["access_token"]
    assert token is not None

    # 3. Access customer profile
    profile_res = client.get(
        "/api/v1/customer/profile",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert profile_res.status_code == 200
    assert profile_res.json()["email"] == unique_email


def test_admin_demo_login_and_invalid_password(client):
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@freightquote.ai", "password": "AdminPass123!"},
    )
    assert login_res.status_code == 200
    token_data = login_res.json()
    assert token_data["role"] == "ADMIN"

    profile_res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token_data['access_token']}"},
    )
    assert profile_res.status_code == 200
    assert profile_res.json()["role"] == "ADMIN"

    invalid_res = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@freightquote.ai", "password": "incorrect"},
    )
    assert invalid_res.status_code == 401


def test_customer_shipment_and_quote_workflow(client):
    # Login as seeded demo customer
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "customer@demo.com", "password": "CustomerPass123!"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create shipment request
    shipment_payload = {
        "origin": "Chennai",
        "destination": "Rotterdam",
        "cargo_type": "General Merchandise",
        "container_type": "20FT Standard",
        "container_quantity": 4,
        "cargo_weight": 24000.0,
        "priority": "BALANCED",
        "special_instructions": "Keep ventilated",
    }
    shipment_res = client.post("/api/v1/customer/shipments", json=shipment_payload, headers=headers)
    assert shipment_res.status_code == 201
    shipment = shipment_res.json()
    shipment_id = shipment["id"]
    assert shipment["origin"] == "Chennai"
    assert shipment["container_quantity"] == 4

    # Run route optimization for this shipment
    recommendations_res = client.get(f"/api/v1/routes/shipments/{shipment_id}/recommendations", headers=headers)
    assert recommendations_res.status_code == 200
    rec_data = recommendations_res.json()
    assert rec_data["total_candidates_found"] >= 1
    selected_route_id = rec_data["balanced_route"]["route_id"]

    # Generate Quotation (Module 2 unified pipeline returns customer-safe Selling Price)
    quote_payload = {
        "shipment_id": shipment_id,
        "selected_route_id": selected_route_id,
        "strategy_used": "BALANCED",
        "trade_off_explanation": rec_data["trade_off_explanation"],
    }
    quote_res = client.post("/api/v1/quotations/", json=quote_payload, headers=headers)
    assert quote_res.status_code == 201
    quote = quote_res.json()
    assert quote["quote_number"].startswith("FQ-")
    assert quote["estimated_total_usd"] > 0
    assert "operating_cost_usd" not in quote
    assert "expected_profit_usd" not in quote
    assert "base_freight_usd" not in quote

    # Download PDF
    pdf_res = client.get(f"/api/v1/quotations/{quote['id']}/pdf", headers=headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert len(pdf_res.content) > 1000  # valid PDF bytes


def test_pdf_generation_standalone():
    pdf_bytes = generate_quotation_pdf(
        quotation_number="FQ-TEST-9999",
        created_at=datetime.utcnow(),
        customer_name="Jane Doe",
        customer_email="jane@example.com",
        company_name="Acme Shipping Corp",
        origin="Mumbai",
        destination="Hamburg",
        cargo_type="Dry General",
        container_type="40FT High Cube",
        container_quantity=2,
        total_weight_kg=15000.0,
        selected_route_id="R-TEST-01",
        distance_nm=6800.0,
        transit_days=24.0,
        transshipments=0,
        route_type="Direct",
        base_freight_usd=1950.0,
        estimated_total_usd=3900.0,
        strategy_used="Balanced",
        trade_off_explanation="Direct express service saving 6 days.",
    )
    assert isinstance(pdf_bytes, bytes)
    assert pdf_bytes.startswith(b"%PDF")

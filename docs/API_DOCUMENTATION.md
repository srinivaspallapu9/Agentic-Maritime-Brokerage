# REST API Documentation (v1)

Base URL: `http://localhost:8000/api/v1`

---

## 1. Authentication (`/auth`)

### `POST /auth/signup`
Creates a new customer shipper account.
- **Request Body:**
  ```json
  {
    "email": "shipper@logistics.com",
    "password": "Password123!",
    "full_name": "Cargo Director",
    "company_name": "Pacific Trade Ltd",
    "phone_number": "+1-800-555-0199",
    "country": "Singapore"
  }
  ```
- **Response:** `201 Created` with User object.

### `POST /auth/login`
Authenticates a user and issues a JWT Bearer token.
- **Request Body:**
  ```json
  {
    "email": "customer@demo.com",
    "password": "CustomerPass123!"
  }
  ```
- **Response:** `200 OK`
  ```json
  {
    "access_token": "<jwt_token>",
    "token_type": "bearer",
    "role": "CUSTOMER",
    "user_id": "<uuid>",
    "full_name": "Global Logistics Manager",
    "email": "customer@demo.com"
  }
  ```

### `GET /auth/me`
Returns the currently authenticated user's profile.
- **Headers:** `Authorization: Bearer <token>`

---

## 2. Customer Portal (`/customer`)

### `GET /customer/dashboard`
Returns customer shipment counts, quote counts, and recent shipments.

### `POST /customer/shipments`
Registers a new container shipment demand.
- **Request Body:**
  ```json
  {
    "origin": "Chennai",
    "destination": "Rotterdam",
    "cargo_type": "General Merchandise",
    "container_type": "20FT Standard",
    "container_quantity": 2,
    "cargo_weight": 24000.0,
    "priority": "BALANCED",
    "special_instructions": "Ventilated container required"
  }
  ```

### `GET /customer/shipments`
Lists all shipment requests belonging to the current authenticated customer.

---

## 3. Route Intelligence Agent (`/routes`)

### `POST /routes/optimize`
Directly evaluates an origin and destination port using the deterministic Route Optimization Agent.
- **Request Body:**
  ```json
  {
    "origin": "Chennai",
    "destination": "Rotterdam",
    "container_quantity": 2,
    "priority": "BALANCED"
  }
  ```
- **Response:** `200 OK`
  Contains `cheapest_route`, `fastest_route`, `balanced_route`, full ranked `candidates` list, and `trade_off_explanation`.

### `GET /routes/shipments/{shipment_id}/recommendations`
Runs route intelligence against an existing registered shipment.

### `GET /routes/ports`
Lists all unique origin and destination ports available in the active dataset.

---

## 4. Freight Quotations (`/quotations`)

### `POST /quotations/`
Generates an official commercial freight quotation from a selected candidate route.
- **Request Body:**
  ```json
  {
    "shipment_id": "<shipment_uuid>",
    "selected_route_id": "R001",
    "strategy_used": "BALANCED"
  }
  ```
- **Response:** `201 Created` with Quotation record and assigned `FQ-YYYYMMDD-XXXXXX` number.

### `GET /quotations/`
Lists all quotations issued for the authenticated customer.

### `GET /quotations/{quotation_id}/pdf`
Generates and downloads the official ReportLab PDF freight quotation document.
- **Response:** `200 OK` (Content-Type: `application/pdf`)

---

## 5. Operations Admin Portal (`/admin`)

- `GET /admin/dashboard`: Global operations KPIs, revenue pipeline, and shipment breakdown.
- `GET /admin/customers`: Customer directory.
- `PUT /admin/customers/{id}/status?is_active=bool`: Toggles customer account status.
- `POST /admin/routes/upload`: Uploads and validates a new CSV route dataset.
- `GET /admin/routes/datasets`: Lists all dataset versions and record counts.
- `POST /admin/routes/datasets/{id}/activate`: Sets active dataset version.
- `GET /admin/shipments`: All global shipment requests.
- `GET /admin/quotations`: All brokerage quotations.
- `GET /admin/audit-logs`: Immutable system compliance and security audit logs.

---

## 6. Module 2 — Pricing, Margin & Customer Quotation Endpoints

### Customer Quotation & Currency Endpoints
- `POST /api/v1/customer/quotations/generate`: Executes unified Route -> Pricing -> Margin -> Currency pipeline and returns customer-safe `QuotationCustomerResponse` (hides internal operating cost, surcharges, margin, and profit).
- `GET /api/v1/customer/quotations`: Lists authenticated customer's quotations with display currency & USD equivalent.
- `GET /api/v1/customer/quotations/{quotation_id}`: Detailed customer-safe quotation and candidate routes.
- `POST /api/v1/customer/quotations/{quotation_id}/accept`: Accepts quotation and locks financial & FX snapshots.
- `POST /api/v1/customer/location-currency`: Consented geolocation coordinate reverse-lookup or manual country/currency update.

### Admin Pricing & Financial Endpoints
- `GET /api/v1/admin/pricing`: Lists all pricing records with 1-TEU USD modeled operating cost, selling price, profit, and actual margin.
- `POST /api/v1/admin/pricing`: Adds a validated pricing record linked to an active `route_id`.
- `PUT /api/v1/admin/pricing/{pricing_id}`: Updates surcharges, demand factor, target margin, or `is_active` toggle.
- `POST /api/v1/admin/pricing/upload`: Validates and imports `pricing.csv` against active routes.
- `GET /api/v1/admin/pricing/validate`: Reports matched routes, routes missing pricing (`INSUFFICIENT_PRICING_DATA`), orphaned pricing IDs, and margin policy violations.
- `GET /api/v1/admin/margin-policy` & `PUT /api/v1/admin/margin-policy`: View and configure authoritative minimum/maximum permitted margin percentages.
- `GET /api/v1/admin/quotations`: Admin ledger with USD operating cost, margin, profit, selling price, and customer FX snapshot.
- `GET /api/v1/admin/quotations/{quotation_id}/financial-breakdown`: Full internal financial breakdown for a single quotation.

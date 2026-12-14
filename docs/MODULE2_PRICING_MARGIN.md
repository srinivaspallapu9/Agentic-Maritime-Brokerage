# FreightQuote AI — Module 2: Pricing Intelligence, Margin Optimization & Currency Conversion

## 1. End-to-End Orchestration Pipeline

```text
Customer Request
  -> Module 1: Route Optimization Agent (route scoring & candidate selection)
  -> Module 2A: Pricing Intelligence Agent (modeled operating cost in USD via Decimal)
  -> Module 2B: Margin Optimization Agent (authoritative margin policy + selling price in USD)
  -> Currency Conversion Service (consented country detection + cached FX rate)
  -> Atomic Quotation & Snapshot Persistence (PostgreSQL)
  -> Customer-Safe Quotation Response | Admin USD Financial Breakdown
```

---

## 2. Pricing Intelligence Agent (`backend/app/agents/pricing_agent/`)

- **Dataset (`backend/app/datasets/pricing.csv`)**:
  Columns: `pricing_id,route_id,fuel_surcharge_usd,port_charge_usd,demand_factor,risk_surcharge_usd,target_margin_percent`
  Loaded on bootstrap via `PricingDatasetLoader` into PostgreSQL `pricing_records` (source of truth), with fallback to `pricing.csv` for offline unit tests.
- **Operating Cost & Demand Adjustment Formula** (`Decimal` arithmetic, `ROUND_HALF_UP`):
  $$\text{Base Charges} = \text{Base Freight} + \text{Fuel Surcharge} + \text{Port Charge} + \text{Risk Surcharge}$$
  $$\text{Adjusted Operating Cost} = (\text{Base Charges} \times \text{Container Quantity}) \times \text{Demand Factor}$$
  - `demand_factor = 0.95` reduces modeled cost by 5%.
  - `demand_factor = 1.05` increases modeled cost by 5%.
  - Explicitly documented as a modeled dataset calculation, never claimed as a live carrier market spot quote.
- **Weight Handling**:
  - Preserves Module 1 `cargo_weight` collection and route ranking without applying arbitrary per-KG fees or double-counting freight.
  - Enforces `VERIFIED_MAX_WEIGHT_PER_CONTAINER_KG` only when explicitly configured; otherwise records weight metadata with `WEIGHT_RECORDED_NO_WEIGHT_PRICING`.
- **Missing Pricing Policy**:
  - Never invents missing pricing data. If an active route has no active pricing record, returns `INSUFFICIENT_PRICING_DATA` and blocks quotation generation (`HTTP 422`).

---

## 3. Margin Optimization Agent (`backend/app/agents/margin_agent/`)

- **True Margin Formula** (`Decimal` arithmetic, NOT markup):
  $$\text{Selling Price} = \frac{\text{Operating Cost}}{1 - \frac{\text{Target Margin \%}}{100}}$$
  $$\text{Expected Profit} = \text{Selling Price} - \text{Operating Cost}$$
  $$\text{Actual Margin \%} = \frac{\text{Expected Profit}}{\text{Selling Price}} \times 100$$
- **Authoritative Admin Policy (`margin_policies`)**:
  - Enforces `min_margin_percent` and optional `max_margin_percent`.
  - Rejects `target_margin_percent >= 100%`, `< 0%`, or policy violations (`BELOW_MINIMUM_MARGIN` / `EXCEEDS_MAXIMUM_MARGIN`) instead of silently overwriting targets or issuing under-margin quotes.

---

## 4. Currency Conversion & Geolocation (`backend/app/services/currency_service.py`)

- **Internal Base Currency**: `USD` for all cost, margin, and profit accounting.
- **Consented Location Detection**: Browser Geolocation coordinates are sent to `POST /api/v1/customer/location-currency` only after user action/consent, reverse-geocoded to country + ISO 4217 currency code, and only `country` and `preferred_currency` are persisted (GPS coordinates are never saved).
- **FX Rates & Fallback**: Backend-only integration via `EXCHANGE_RATE_API_URL` and `EXCHANGE_RATE_API_KEY` environment variables with in-memory TTL cache (`EXCHANGE_RATE_CACHE_TTL_SECONDS`). Never fabricates rates; falls back cleanly to original `USD` on timeout/failure.
- **Snapshots**: Accepted quotations lock `is_snapshot_locked = True` to preserve `original_amount`, `display_currency`, `exchange_rate`, `converted_amount`, `exchange_rate_source`, and `exchange_rate_timestamp`.

# Database Schema Documentation

## 1. Relational Entity-Relationship Diagram

```mermaid
erDiagram
    users ||--o{ shipment_requests : "places"
    users ||--o{ quotations : "receives"
    users ||--o{ route_datasets : "uploads"
    users ||--o{ audit_logs : "triggers"
    shipment_requests ||--o{ quotations : "quoted_in"
    quotations ||--o{ quotation_routes : "contains_candidates"
    route_datasets ||--o{ dataset_routes : "contains_routes"

    users {
        string id PK "UUID"
        string email UK "Unique lowercase email"
        string password_hash "Argon2 password hash"
        string full_name "User full name"
        string company_name "Organization name"
        string phone "Contact phone"
        string country "Country of origin"
        string role "ADMIN | CUSTOMER"
        boolean is_active "Active status"
        datetime created_at
        datetime updated_at
    }

    shipment_requests {
        string id PK "UUID"
        string customer_id FK "References users(id)"
        string origin "Port of origin"
        string destination "Port of destination"
        string cargo_type "Cargo classification"
        string container_type "Container spec"
        int container_quantity "TEU unit quantity"
        float cargo_weight "Gross weight in kg"
        string priority "COST | SPEED | BALANCED"
        text special_instructions
        string status "PENDING | OPTIMIZED | QUOTED | COMPLETED | CANCELLED"
        datetime created_at
    }

    quotations {
        string id PK "UUID"
        string quote_number UK "FQ-YYYYMMDD-XXXXXX"
        string customer_id FK "References users(id)"
        string shipment_id FK "References shipment_requests(id)"
        string selected_route_id "Route ID from dataset"
        string strategy_used "COST | SPEED | BALANCED"
        float base_freight_usd "Rate per container"
        int container_quantity "Quantity quoted"
        float estimated_total_usd "Total freight amount"
        float transit_days "Transit days for selected route"
        string status "ISSUED | ACCEPTED | REJECTED"
        string currency "USD"
        string trade_off_explanation "Agent rationale"
        datetime valid_until "30 days validity"
        datetime created_at
    }

    quotation_routes {
        string id PK "UUID"
        string quotation_id FK "References quotations(id)"
        string route_id "Route ID"
        string origin "Origin port"
        string destination "Destination port"
        float distance_nm "Nautical distance"
        float transit_days "Transit days"
        int transshipments "Number of stops"
        string route_type "Direct | Transshipment"
        float base_freight_usd "Unit rate"
        float estimated_total_usd "Calculated total"
        float route_score "Composite score"
        string is_cheapest "true | false"
        string is_fastest "true | false"
        string is_balanced "true | false"
    }

    route_datasets {
        string id PK "UUID"
        string version UK "e.g. v1, v2"
        string filename "Original CSV filename"
        int total_records "Row count"
        int valid_records "Passed records"
        int invalid_records "Rejected records"
        boolean is_active "Active dataset flag"
        string status "ACTIVE | SUPERSEDED"
        string uploaded_by FK "References users(id)"
        datetime uploaded_at
    }

    dataset_routes {
        string id PK "UUID"
        string dataset_id FK "References route_datasets(id)"
        string route_id "Route identifier"
        string origin "Origin port"
        string destination "Destination port"
        float distance_nm "Distance"
        float transit_days "Days"
        int transshipments "Stops"
        string route_type "Direct | Transshipment"
        float base_freight_usd "Tariff rate"
    }

    audit_logs {
        string id PK "UUID"
        string user_id FK "References users(id)"
        string user_email "Actor email"
        string action "Event action name"
        string resource_type "Entity modified"
        string resource_id "ID of affected entity"
        text details "JSON event payload"
        string ip_address "Client IP address"
        datetime created_at
    }

    pricing_records {
        string id PK "UUID"
        string pricing_id UK "e.g. P001"
        string route_id UK "References active route_id"
        numeric fuel_surcharge_usd "Non-negative USD surcharge"
        numeric port_charge_usd "Non-negative USD charge"
        numeric demand_factor "Market multiplier > 0"
        numeric risk_surcharge_usd "Non-negative USD surcharge"
        numeric target_margin_percent "0 <= margin < 100"
        boolean is_active "Active pricing flag"
        string source "pricing.csv or admin"
        datetime updated_at
    }

    margin_policies {
        string id PK "UUID"
        string policy_name UK "DEFAULT_BROKERAGE_POLICY"
        numeric min_margin_percent "Minimum permitted margin"
        numeric max_margin_percent "Optional maximum margin"
        boolean is_active "Policy active flag"
        datetime updated_at
    }
```

> **Module 2 Quotation Extensions:** `users.preferred_currency` and additive columns on `quotations` (`pricing_record_id`, `fuel_surcharge_usd`, `port_charge_usd`, `risk_surcharge_usd`, `demand_factor`, `operating_cost_usd`, `target_margin_percent`, `actual_margin_percent`, `selling_price_usd`, `expected_profit_usd`, `weight_validation_status`, `pricing_explanation`, `base_currency`, `display_currency`, `original_amount`, `exchange_rate`, `converted_amount`, `exchange_rate_source`, `exchange_rate_timestamp`, `is_snapshot_locked`) are applied via Alembic revision `20261204_01`.

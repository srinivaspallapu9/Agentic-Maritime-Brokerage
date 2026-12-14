# FreightQuote AI — Architecture Documentation

## 1. System Overview

**FreightQuote AI** is an intelligent, autonomous maritime freight brokerage platform designed to streamline ocean container transportation. The system connects commercial cargo shippers with deterministic route intelligence and instant freight quotation generation.

The platform is designed with clean modular tiers:
1. **Frontend Presentation Tier**: React 18, Vite, TypeScript, React Router, Tailwind CSS, Lucide icons, and Recharts.
2. **Backend Application Tier**: Python 3.13, FastAPI (ASGI), Pydantic v2 data models, and ReportLab PDF document engine.
3. **Autonomous Intelligence Tier**: Route Optimization Agent (Route Desk) executing deterministic multi-criteria scoring and trade-off analysis over verified maritime schedules.
4. **Data Persistence Tier**: PostgreSQL 16 relational storage orchestrated via SQLAlchemy 2.0 ORM and Alembic schema migrations.

```
+-------------------------------------------------------------------------------+
|                             CLIENT BROWSER                                    |
|   +----------------------------+            +-----------------------------+   |
|   |   Customer Shipper Portal  |            |   Operations Admin Portal   |   |
|   +----------------------------+            +-----------------------------+   |
+---------------------------------------+---------------------------------------+
                                        | (HTTPS / REST API / JWT)
                                        v
+-------------------------------------------------------------------------------+
|                       FASTAPI APPLICATION SERVER                              |
|                                                                               |
|   [/api/v1/auth]       [/api/v1/customer]       [/api/v1/admin]               |
|   [/api/v1/routes]     [/api/v1/quotations]     [/health]                     |
|                                                                               |
|   +-----------------------+   +-----------------------+   +---------------+   |
|   | Security & JWT Auth   |   | PDF Quotation Engine  |   | Audit Logger  |   |
|   | (Argon2 Hashing)      |   | (ReportLab Flowables) |   | (Compliance)  |   |
|   +-----------------------+   +-----------------------+   +---------------+   |
+---------------------------------------+---------------------------------------+
                                        |
       +--------------------------------+--------------------------------+
       |                                                                 |
       v                                                                 v
+-----------------------------+                    +-----------------------------+
|    ROUTE INTELLIGENCE AGENT |                    |     POSTGRESQL DATABASE     |
|  - CSV Dataset Loader       |                    |  - users                    |
|  - Dataframe Validator      |                    |  - shipment_requests        |
|  - Port Normalizer          |                    |  - quotations               |
|  - Route Matcher (Pandas)   |                    |  - quotation_routes         |
|  - Multi-Attribute Scorer   |                    |  - route_datasets           |
|  - Deterministic Ranker     |                    |  - dataset_routes           |
|  - Trade-off Explainer      |                    |  - audit_logs               |
+-----------------------------+                    +-----------------------------+
```

---

## 2. Directory Structure

```
Agentic-Maritime-Brokerage/
├── backend/
│   ├── app/
│   │   ├── agents/
│   │   │   └── route_agent/       # Modular Route Optimization Agent
│   │   │       ├── __init__.py
│   │   │       ├── agent.py       # Central agent coordinator
│   │   │       ├── loader.py      # Thread-safe dataset caching
│   │   │       ├── validator.py   # Maritime dataset validation rules
│   │   │       ├── matcher.py     # Port normalization & route filtering
│   │   │       ├── scorer.py      # Inverted min-max scoring engine
│   │   │       ├── ranker.py      # Category selector & deterministic ranker
│   │   │       ├── explainer.py   # Trade-off rationale generator
│   │   │       └── schemas.py     # Agent request/result Pydantic models
│   │   ├── api/
│   │   │   └── v1/
│   │   │       ├── api.py         # Master router
│   │   │       ├── deps.py        # Dependency injection & RBAC checks
│   │   │       ├── auth.py        # Authentication endpoints
│   │   │       ├── customer.py    # Customer portal endpoints
│   │   │       ├── admin.py       # Brokerage operations endpoints
│   │   │       ├── route_agent.py # Route optimization endpoints
│   │   │       └── quotations.py  # Quotation endpoints & PDF download
│   │   ├── core/
│   │   │   ├── config.py          # Settings from .env
│   │   │   └── security.py        # Argon2 & JWT utilities
│   │   ├── database/
│   │   │   ├── base.py            # SQLAlchemy DeclarativeBase
│   │   │   └── session.py         # Engine & SessionLocal
│   │   ├── datasets/
│   │   │   └── route.csv          # 61+ benchmark route records
│   │   ├── models/                # SQLAlchemy ORM models
│   │   ├── schemas/               # Pydantic v2 schemas
│   │   ├── services/              # Business logic layer
│   │   ├── utils/
│   │   │   └── pdf.py             # ReportLab PDF generator
│   │   └── main.py                # FastAPI app initialization
│   ├── tests/                     # Pytest suite
│   ├── main.py                    # Server startup script
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/            # Reusable UI & Route Agent components
│   │   ├── context/               # AuthContext state management
│   │   ├── pages/
│   │   │   ├── auth/              # LoginPage, SignupPage
│   │   │   ├── customer/          # Customer dashboards & Route Desk
│   │   │   └── admin/             # Operations & Audit logs
│   │   ├── services/              # Axios API client
│   │   ├── types/                 # TypeScript interfaces
│   │   ├── App.tsx                # React Router routing
│   │   └── main.tsx               # Entry point
│   ├── package.json
│   ├── tailwind.config.js
│   └── vite.config.ts
├── scripts/
│   └── seed_admin.py              # Database seeder
├── docs/                          # Architecture & API documentation
├── .env.example
└── README.md
```

---

## 3. Role-Based Access Control (RBAC)

The system enforces strict multi-tenant boundaries between two primary roles:

| Role | Access Scope | Endpoints |
|---|---|---|
| **CUSTOMER** | Limited strictly to own shipments, personal quotes, profile, and route discovery. | `/api/v1/customer/*`, `/api/v1/routes/*`, `/api/v1/quotations/*` (filtered by `customer_id`) |
| **ADMIN** | Full administrative visibility across all customers, all shipment requests, all quotations, route dataset uploading/activation, and audit trail. | `/api/v1/admin/*`, plus supervisor view on all resources |

# FreightQuote AI — Autonomous Maritime Freight Brokerage Platform

An intelligent, autonomous maritime freight brokerage and route optimization platform built with **Python 3.13**, **FastAPI**, **React 18**, **TypeScript**, **PostgreSQL**, and **ReportLab**.

The platform connects commercial cargo shippers with deterministic multi-criteria route intelligence, transparent trade-off analyses, and instant PDF freight quotations.

---

## 🌟 Key Highlights & Architecture

- **Autonomous Route Optimization Agent (Module 1)**: Pure deterministic Python/Pandas route discovery and multi-criteria scoring over verified carrier schedules. Identifies **Cheapest**, **Fastest**, and **Balanced** routes with zero stochastic hallucination.
- **Pricing Intelligence & Margin Optimization Agents (Module 2)**: Decimal-precision operating cost modeling (`Base Charges * Demand Factor`), true margin selling price (`Operating Cost / (1 - Margin)`), authoritative admin margin policies, and consented country/currency conversion (`CurrencyService`) with locked quotation snapshots.
- **Role-Based Portals**:
  - **Customer Shipper Portal**: Dashboard, New Shipment wizard, interactive Route Intelligence Desk, My Shipments, My Quotations, and Company Profile.
  - **Operations Admin Portal**: Executive control center, customer directory, route dataset versioning & upload validation, global shipment requests, and compliance audit trail.
- **Enterprise Security**: Argon2 password hashing, JWT Bearer authentication, and row-level authorization.
- **Official Commercial PDF Export**: Vector-formatted, professional maritime freight quotations with barcode-style identifiers, rate breakdown, and legal broker terms generated via ReportLab.
- **Production Data Persistence**: PostgreSQL 16 database storing users, shipment demands, quotation routes, and immutable audit logs.

---

## 🚀 Quickstart Guide

### 1. Prerequisites
- Python 3.11+ (Python 3.13 tested)
- Node.js 18+ & npm
- PostgreSQL 14+ running locally on port 5432

### 2. Environment Configuration
Ensure `.env` exists in the project root (copied from `.env.example`):
```env
PROJECT_NAME="FreightQuote AI"
ENVIRONMENT="development"
DEBUG=True

DATABASE_URL="postgresql://postgres:root@localhost:5432/freightquote_ai"

JWT_SECRET_KEY="freightquote-ai-super-secret-jwt-signing-key-change-in-prod"
JWT_ALGORITHM="HS256"
ACCESS_TOKEN_EXPIRE_MINUTES=1440

DATASET_PATH="app/datasets/route.csv"

WEIGHT_COST=0.40
WEIGHT_TRANSIT=0.35
WEIGHT_DISTANCE=0.15
WEIGHT_TRANSSHIPMENTS=0.10
```

### 3. Database Initialization & Seeding
Run the database migration and seed script to create all relational tables and initial accounts:
```bash
python scripts/seed_admin.py
```

Default credentials seeded:
- **Operations Admin:** `admin@freightquote.ai` / `AdminPass123!`
- **Demo Customer:** `customer@demo.com` / `CustomerPass123!`

---

## 🏃 Running the Application

### 1. Start FastAPI Backend Server
```bash
cd backend
python main.py
```
Backend API will start at: `http://localhost:8000`  
Interactive Swagger OpenAPI Docs: `http://localhost:8000/docs`

### 2. Start React + Vite Frontend
```bash
cd frontend
npm run dev
```
Frontend Web Portal will start at: `http://localhost:5173`

---

## 🧪 Testing & Verification

### Run Backend Pytest Suite
All 11 unit and integration tests (CSV validation, port normalization, min-max inverted scoring, zero-division protection, ranking heuristics, quotation calculations, and PDF generation):
```bash
python -m pytest backend/tests/ -v
```

### Build Frontend for Production
```bash
cd frontend
npm run build
```

---

## 📁 Technical Documentation

- [System Architecture](docs/ARCHITECTURE.md)
- [Module 2: Pricing, Margin & Currency Specification](docs/MODULE2_PRICING_MARGIN.md)
- [Route Intelligence Agent Specification](docs/ROUTE_AGENT.md)
- [Relational Database Schema & ERD](docs/DATABASE_SCHEMA.md)
- [REST API v1 Specification](docs/API_DOCUMENTATION.md)

---

## 📄 License
MIT License. Developed for FreightQuote AI Maritime Brokerage Platform.

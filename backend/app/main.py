from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.database.session import engine, check_db_connection
from app.database.base import Base
import app.models  # Ensure all SQLAlchemy models are registered
from app.agents.route_agent.loader import RouteDatasetLoader
from app.agents.pricing_agent.pricing_loader import PricingDatasetLoader
from app.api.v1.api import api_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: test database connection and create tables
    db_connected, _ = check_db_connection()
    if db_connected:
        try:
            Base.metadata.create_all(bind=engine)
            print("Successfully verified/created database tables.")
        except Exception as e:
            print(f"Warning: Could not create tables automatically: {e}")
    else:
        print("Warning: Database connection failed during startup.")

    # Load initial route dataset from active PostgreSQL dataset (or local fallback)
    df = RouteDatasetLoader.load_initial_dataset()
    loader_instance = RouteDatasetLoader.get_instance()
    print(f"Route Intelligence Agent initialized with {len(df)} routes (version: {loader_instance.get_version()}, active dataset: {loader_instance.get_dataset_id()}).")

    # Load initial pricing dataset & ensure full coverage for active routes in PostgreSQL
    try:
        from app.database.session import SessionLocal
        from app.services.pricing_service import PricingService
        if db_connected:
            db = SessionLocal()
            try:
                PricingService._ensure_seeded(db, backfill_estimates=True)
                p_df = PricingDatasetLoader.get_dataset(db=db)
            finally:
                db.close()
        else:
            valid_ids = set(df["route_id"].astype(str).str.strip()) if not df.empty else None
            p_df = PricingDatasetLoader.load_initial_dataset(valid_route_ids=valid_ids)
        print(f"Pricing Intelligence Agent initialized with {len(p_df)} active pricing records.")
    except Exception as exc:
        print(f"Warning: Pricing dataset initialization notice: {exc}")

    yield
    # Shutdown logic if any
    print("Application shutting down.")


app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Intelligent Agentic Maritime Brokerage Platform - Route Optimization & Freight Quotation Engine",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://localhost:8080",
        "*"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API v1 router
app.include_router(api_router)


@app.get("/health", tags=["Health"])
def health_check():
    db_healthy, _ = check_db_connection()
    active_dataset_count = len(RouteDatasetLoader.get_dataset())
    return {
        "status": "online" if db_healthy else "degraded",
        "database": "connected" if db_healthy else "disconnected",
        "active_routes_count": active_dataset_count,
        "service": settings.PROJECT_NAME,
    }


@app.get("/", tags=["Root"])
def root():
    return {
        "message": f"Welcome to {settings.PROJECT_NAME} API",
        "docs_url": "/docs",
        "health_check": "/health",
        "api_v1": "/api/v1",
    }

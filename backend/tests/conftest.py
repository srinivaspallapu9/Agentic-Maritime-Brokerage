import os
import sys
import pytest
from fastapi.testclient import TestClient

# Put backend on path
current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.join(current_dir, "..")
sys.path.insert(0, backend_dir)

from app.main import app
from app.database.session import SessionLocal
from app.agents.route_agent.loader import RouteDatasetLoader


@pytest.fixture(scope="session")
def client():
    # Ensure initial dataset loaded
    RouteDatasetLoader.load_initial_dataset()
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="function")
def db_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()

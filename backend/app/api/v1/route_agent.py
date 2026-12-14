from typing import List, Dict
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.api.v1.deps import get_current_user
from app.models.user import User
from app.agents.route_agent.agent import RouteOptimizationAgent
from app.agents.route_agent.schemas import (
    RouteOptimizationRequest,
    RouteOptimizationResult,
)
from app.services.shipment_service import ShipmentService
from app.agents.route_agent.loader import RouteDatasetLoader
from app.agents.route_agent.matcher import PORT_COORDINATES, UNLOCODE_MAP

router = APIRouter(prefix="/routes", tags=["Route Intelligence Agent"])


@router.post("/optimize", response_model=RouteOptimizationResult)
def optimize_route(
    request: RouteOptimizationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Evaluates origin-destination pairs using the deterministic Route Optimization Agent.
    Identifies cheapest, fastest, and balanced routes, ranking candidates and generating trade-offs.
    """
    return RouteOptimizationAgent.optimize_route(request, db=db)


@router.get("/shipments/{shipment_id}/recommendations", response_model=RouteOptimizationResult)
def get_recommendations_for_shipment(
    shipment_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Retrieves the shipment, runs the Route Optimization Agent, and returns recommendations.
    """
    shipment = ShipmentService.get_shipment_by_id(db, shipment_id, current_user)
    
    req = RouteOptimizationRequest(
        origin=shipment.origin,
        destination=shipment.destination,
        container_quantity=shipment.container_quantity,
        priority_preference=shipment.priority,
    )
    return RouteOptimizationAgent.optimize_route(req, db=db)


@router.get("/ports", response_model=Dict[str, List[str]])
def list_available_ports(db: Session = Depends(get_db)):
    """
    Lists unique origin and destination ports available in the active dataset.
    """
    df = RouteDatasetLoader.get_dataset(db=db)
    if df.empty:
        return {"origins": [], "destinations": []}
    
    origins = sorted(df["origin"].dropna().unique().tolist())
    destinations = sorted(df["destination"].dropna().unique().tolist())
    return {
        "origins": origins,
        "destinations": destinations,
    }


@router.get("/ports/coordinates")
def list_port_coordinates(db: Session = Depends(get_db)):
    """
    Returns verified WGS84 coordinates for all ports in the active dataset.
    """
    df = RouteDatasetLoader.get_dataset(db=db)
    ports = set()
    if not df.empty:
        ports.update(df["origin"].dropna().astype(str).str.strip().tolist())
        ports.update(df["destination"].dropna().astype(str).str.strip().tolist())

    reverse_unlocode = {v: k for k, v in UNLOCODE_MAP.items()}
    catalog = {}
    for p in sorted(ports or PORT_COORDINATES.keys()):
        coords = PORT_COORDINATES.get(p)
        if coords:
            catalog[p] = {
                "lat": coords[0],
                "lng": coords[1],
                "unlocode": reverse_unlocode.get(p),
                "verified": True,
            }
    return catalog

from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, model_validator


class OptimizationPriority(str, Enum):
    COST = "COST"
    SPEED = "SPEED"
    BALANCED = "BALANCED"


class RouteType(str, Enum):
    DIRECT = "Direct"
    TRANSSHIPMENT = "Transshipment"


class RouteStopSchema(BaseModel):
    sequence_order: int
    port_name: str
    port_role: str  # ORIGIN | TRANSSHIPMENT | DESTINATION
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    is_verified: bool = True
    source: str = "verified_port_catalog"


class RouteCandidate(BaseModel):
    route_id: str
    origin: str
    destination: str
    distance_nm: float
    transit_days: float
    transshipments: int
    route_type: str
    base_freight_usd: float
    cost_score: float = 0.0
    speed_score: float = 0.0
    balanced_score: float = 0.0
    score: float = 0.0
    rank: int = 1
    diff_cheapest_usd: float = 0.0
    diff_fastest_days: float = 0.0
    pct_cheapest_diff: float = 0.0
    pct_fastest_diff: float = 0.0
    is_cheapest: bool = False
    is_fastest: bool = False
    is_balanced: bool = False
    estimated_total_usd: float = 0.0
    origin_coords: Optional[List[float]] = None
    destination_coords: Optional[List[float]] = None
    stops: List[RouteStopSchema] = []
    has_verified_intermediate_stops: bool = False
    geometry_status: str = "ENDPOINTS_ONLY_UNVERIFIED_STOPS"
    geometry_notice: str = ""

    @model_validator(mode="after")
    def populate_defaults(self):
        if self.score == 0.0 and self.balanced_score != 0.0:
            self.score = self.balanced_score
        if self.estimated_total_usd == 0.0 and self.base_freight_usd > 0:
            self.estimated_total_usd = self.base_freight_usd
        return self


class RouteOptimizationRequest(BaseModel):
    origin: str = Field(..., min_length=2, max_length=100)
    destination: str = Field(..., min_length=2, max_length=100)
    priority: OptimizationPriority = Field(default=OptimizationPriority.BALANCED)
    priority_preference: Optional[str] = None
    cargo_type: Optional[str] = Field(default="Dry General")
    container_type: Optional[str] = Field(default="20FT")
    container_quantity: int = Field(default=1, ge=1)
    cargo_weight: Optional[float] = Field(default=1000.0, gt=0)
    departure_date: Optional[str] = None
    shipment_reference: Optional[str] = None

    @model_validator(mode="before")
    def harmonize_priority(cls, values: Any):
        if isinstance(values, dict):
            p = values.get("priority_preference") or values.get("priority")
            if p:
                p_str = p.value if isinstance(p, OptimizationPriority) else str(p).upper()
                if p_str in ["COST", "CHEAPEST"]:
                    values["priority"] = OptimizationPriority.COST
                elif p_str in ["SPEED", "FASTEST"]:
                    values["priority"] = OptimizationPriority.SPEED
                else:
                    values["priority"] = OptimizationPriority.BALANCED
        return values


class RouteRecommendation(BaseModel):
    category: str  # CHEAPEST, FASTEST, BALANCED
    route: RouteCandidate
    explanation: str


class RouteOptimizationResult(BaseModel):
    origin: str
    destination: str
    priority: OptimizationPriority
    total_candidates: int
    total_candidates_found: int = 0
    cheapest_route: Optional[RouteCandidate] = None
    fastest_route: Optional[RouteCandidate] = None
    balanced_route: Optional[RouteCandidate] = None
    selected_route: Optional[RouteCandidate] = None
    alternatives: List[RouteCandidate] = []
    candidates: List[RouteCandidate] = []
    explanation: str = ""
    trade_off_explanation: str = ""
    dataset_version: str = "v1.0"
    dataset_id: Optional[str] = None
    timestamp: str

    @model_validator(mode="after")
    def harmonize_result(self):
        if self.total_candidates_found == 0:
            self.total_candidates_found = self.total_candidates
        if not self.trade_off_explanation and self.explanation:
            self.trade_off_explanation = self.explanation
        if not self.explanation and self.trade_off_explanation:
            self.explanation = self.trade_off_explanation
        if not self.candidates and self.alternatives:
            self.candidates = self.alternatives
        if not self.alternatives and self.candidates:
            self.alternatives = self.candidates
        return self

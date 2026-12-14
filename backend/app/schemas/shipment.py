from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ShipmentCreate(BaseModel):
    origin: str = Field(..., min_length=2, description="Origin port name")
    destination: str = Field(..., min_length=2, description="Destination port name")
    cargo_type: str = Field(default="General Merchandise")
    container_type: str = Field(default="20FT Standard")
    container_quantity: int = Field(default=1, ge=1, le=500)
    cargo_weight: float = Field(default=1000.0, gt=0)
    departure_date: Optional[str] = None
    priority: str = Field(default="BALANCED")
    special_instructions: Optional[str] = None


class ShipmentUpdate(BaseModel):
    status: Optional[str] = None
    special_instructions: Optional[str] = None


class ShipmentResponse(BaseModel):
    id: str
    customer_id: str
    origin: str
    destination: str
    cargo_type: str
    container_type: str
    container_quantity: int
    cargo_weight: float
    departure_date: Optional[str] = None
    priority: str
    special_instructions: Optional[str] = None
    status: str
    created_at: datetime

    class Config:
        from_attributes = True

import uuid
from enum import Enum
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, Float, Text, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.database.base import Base


class CargoType(str, Enum):
    GENERAL_MERCHANDISE = "General Merchandise"
    DRY_BULK = "Dry Bulk"
    REEFER = "Refrigerated / Reefer"
    HAZMAT = "Hazardous / Chemicals"
    MACHINERY = "Industrial Machinery"
    ELECTRONICS = "Consumer Electronics"


class ContainerType(str, Enum):
    STANDARD_20FT = "20FT Standard"
    STANDARD_40FT = "40FT Standard"
    HIGH_CUBE_40FT = "40FT High Cube"
    REEFER_40FT = "40FT Reefer"


class RoutingPriority(str, Enum):
    COST = "COST"
    SPEED = "SPEED"
    BALANCED = "BALANCED"


class ShipmentStatus(str, Enum):
    PENDING = "PENDING"
    QUOTED = "QUOTED"
    BOOKED = "BOOKED"
    IN_TRANSIT = "IN_TRANSIT"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"


class ShipmentRequest(Base):
    __tablename__ = "shipment_requests"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    customer_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    origin = Column(String(128), nullable=False, index=True)
    destination = Column(String(128), nullable=False, index=True)
    cargo_type = Column(String(64), nullable=False, default=CargoType.GENERAL_MERCHANDISE.value)
    container_type = Column(String(32), nullable=False, default=ContainerType.STANDARD_20FT.value)
    container_quantity = Column(Integer, nullable=False, default=1)
    cargo_weight = Column(Float, nullable=False, default=1000.0)  # in kg
    departure_date = Column(String(32), nullable=True)
    priority = Column(String(32), nullable=False, default=RoutingPriority.BALANCED.value)
    special_instructions = Column(Text, nullable=True)
    status = Column(String(32), nullable=False, default=ShipmentStatus.PENDING.value)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    customer = relationship("User", back_populates="shipment_requests")
    quotations = relationship("Quotation", back_populates="shipment", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_shipment_requests_origin_dest", "origin", "destination"),
    )

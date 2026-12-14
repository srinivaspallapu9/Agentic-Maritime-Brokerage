import uuid
from enum import Enum
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey, Index, Boolean
from sqlalchemy.orm import relationship
from app.database.base import Base


class DatasetStatus(str, Enum):
    ACTIVE = "ACTIVE"
    SUPERSEDED = "SUPERSEDED"
    FAILED = "FAILED"


class RouteDataset(Base):
    __tablename__ = "route_datasets"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    version = Column(String(32), nullable=False, unique=True, index=True)
    filename = Column(String(255), nullable=False)
    total_records = Column(Integer, nullable=False, default=0)
    valid_records = Column(Integer, nullable=False, default=0)
    invalid_records = Column(Integer, nullable=False, default=0)
    is_active = Column(Boolean, nullable=False, default=True)
    status = Column(String(32), nullable=False, default=DatasetStatus.ACTIVE.value)
    uploaded_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    uploaded_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    uploader = relationship("User", back_populates="uploaded_datasets")
    routes = relationship("DatasetRoute", back_populates="dataset", cascade="all, delete-orphan")


class DatasetRoute(Base):
    __tablename__ = "dataset_routes"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    dataset_id = Column(String(36), ForeignKey("route_datasets.id", ondelete="CASCADE"), nullable=False, index=True)
    route_id = Column(String(32), nullable=False, index=True)
    origin = Column(String(128), nullable=False, index=True)
    destination = Column(String(128), nullable=False, index=True)
    distance_nm = Column(Float, nullable=False)
    transit_days = Column(Float, nullable=False)
    transshipments = Column(Integer, nullable=False, default=0)
    route_type = Column(String(32), nullable=False, default="Standard")  # Direct, Transshipment
    base_freight_usd = Column(Float, nullable=False)

    dataset = relationship("RouteDataset", back_populates="routes")
    stops = relationship("DatasetRouteStop", back_populates="route", cascade="all, delete-orphan", order_by="DatasetRouteStop.sequence_order")

    __table_args__ = (
        Index("ix_dataset_routes_origin_dest", "origin", "destination"),
    )


class DatasetRouteStop(Base):
    __tablename__ = "dataset_route_stops"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    dataset_route_id = Column(String(36), ForeignKey("dataset_routes.id", ondelete="CASCADE"), nullable=False, index=True)
    sequence_order = Column(Integer, nullable=False)
    port_name = Column(String(128), nullable=False)
    port_role = Column(String(32), nullable=False)  # ORIGIN | TRANSSHIPMENT | DESTINATION
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    is_verified = Column(Boolean, nullable=False, default=True)
    source = Column(String(64), nullable=False, default="verified_port_catalog")

    route = relationship("DatasetRoute", back_populates="stops")

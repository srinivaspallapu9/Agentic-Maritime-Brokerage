from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel


class RouteRecordSchema(BaseModel):
    route_id: str
    origin: str
    destination: str
    distance_nm: float
    transit_days: float
    transshipments: int
    route_type: str
    base_freight_usd: float

    class Config:
        from_attributes = True


class RouteDatasetResponse(BaseModel):
    id: str
    version: str
    filename: str
    total_records: int
    valid_records: int
    invalid_records: int
    status: str
    is_active: bool
    uploaded_at: datetime
    uploaded_by: Optional[str] = None

    class Config:
        from_attributes = True


class DatasetUploadResponse(BaseModel):
    dataset: RouteDatasetResponse
    message: str
    validation_status: str
    total_valid_records: int

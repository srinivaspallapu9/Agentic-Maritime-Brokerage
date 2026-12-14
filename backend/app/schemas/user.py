from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr


class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    company_name: Optional[str] = None
    phone: Optional[str] = None
    country: Optional[str] = None
    preferred_currency: str = "USD"


class UserCreate(UserBase):
    password: str
    role: str = "CUSTOMER"


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    company_name: Optional[str] = None
    phone: Optional[str] = None
    country: Optional[str] = None
    preferred_currency: Optional[str] = None
    is_active: Optional[bool] = None


class LocationCurrencyRequest(BaseModel):
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    country: Optional[str] = None
    preferred_currency: Optional[str] = None


class LocationCurrencyResponse(BaseModel):
    country: Optional[str] = None
    preferred_currency: str
    detection_source: str


class UserResponse(UserBase):
    id: str
    role: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

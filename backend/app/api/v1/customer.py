from typing import List, Dict, Any
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database.session import get_db
from app.api.v1.deps import get_current_customer, get_current_user
from app.models.user import User
from app.models.shipment import ShipmentRequest
from app.models.quotation import Quotation
from app.schemas.user import (
    UserResponse,
    UserUpdate,
    LocationCurrencyRequest,
    LocationCurrencyResponse,
)
from app.schemas.shipment import ShipmentCreate, ShipmentResponse
from app.schemas.quotation import (
    QuotationCreate,
    QuotationCustomerResponse,
    QuotationDetailResponse,
)
from app.services.shipment_service import ShipmentService
from app.services.quotation_service import QuotationService
from app.services.currency_service import CurrencyService, ExchangeRateProviderError

router = APIRouter(prefix="/customer", tags=["Customer Portal"])


@router.get("/dashboard", response_model=Dict[str, Any])
def get_customer_dashboard(
    db: Session = Depends(get_db),
    customer: User = Depends(get_current_customer),
):
    total_shipments = db.query(func.count(ShipmentRequest.id)).filter(ShipmentRequest.customer_id == customer.id).scalar() or 0
    total_quotes = db.query(func.count(Quotation.id)).filter(Quotation.customer_id == customer.id).scalar() or 0
    recent_shipments = (
        db.query(ShipmentRequest)
        .filter(ShipmentRequest.customer_id == customer.id)
        .order_by(ShipmentRequest.created_at.desc())
        .limit(5)
        .all()
    )

    return {
        "customer_id": customer.id,
        "customer_name": customer.full_name,
        "company_name": customer.company_name,
        "total_shipments": total_shipments,
        "total_quotes": total_quotes,
        "recent_shipments": [ShipmentResponse.from_orm(s) for s in recent_shipments],
    }


@router.get("/profile", response_model=UserResponse)
def get_profile(current_user: User = Depends(get_current_user)):
    return current_user


@router.put("/profile", response_model=UserResponse)
def update_profile(
    data: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if data.full_name is not None:
        current_user.full_name = data.full_name
    if data.company_name is not None:
        current_user.company_name = data.company_name
    if data.phone is not None:
        current_user.phone = data.phone
    if data.country is not None:
        current_user.country = data.country
        if data.preferred_currency is None:
            current_user.preferred_currency = CurrencyService.resolve_currency_for_country(data.country)
    if data.preferred_currency is not None:
        current_user.preferred_currency = data.preferred_currency.strip().upper()
    db.commit()
    db.refresh(current_user)
    return current_user


@router.post("/location-currency", response_model=LocationCurrencyResponse)
def detect_or_set_location_currency(
    data: LocationCurrencyRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Resolves customer's country and ISO currency from consented browser coordinates
    (without storing raw GPS coordinates) or explicit country/currency preference.
    """
    detected_country = current_user.country
    detection_source = "registered_profile"
    resolved_currency = current_user.preferred_currency or "USD"

    if data.latitude is not None and data.longitude is not None:
        try:
            country_name, country_code = CurrencyService.reverse_geocode_country(
                data.latitude, data.longitude
            )
            if country_name or country_code:
                detected_country = country_name or country_code
                resolved_currency = CurrencyService.resolve_currency_for_country(
                    country_name, country_code
                )
                detection_source = "geolocation_reverse_geocode"
        except (ExchangeRateProviderError, ValueError):
            # Fallback gracefully to profile country or USD without failing
            resolved_currency = CurrencyService.resolve_currency_for_country(current_user.country)
            detection_source = "profile_fallback"
    elif data.country:
        detected_country = data.country.strip()
        resolved_currency = CurrencyService.resolve_currency_for_country(detected_country)
        detection_source = "explicit_country"

    if data.preferred_currency:
        resolved_currency = data.preferred_currency.strip().upper()
        detection_source = "explicit_currency"

    current_user.country = detected_country
    current_user.preferred_currency = resolved_currency
    db.commit()
    db.refresh(current_user)

    return LocationCurrencyResponse(
        country=detected_country,
        preferred_currency=resolved_currency,
        detection_source=detection_source,
    )


@router.post("/shipments", response_model=ShipmentResponse, status_code=status.HTTP_201_CREATED)
def create_shipment(
    data: ShipmentCreate,
    db: Session = Depends(get_db),
    customer: User = Depends(get_current_customer),
):
    return ShipmentService.create_shipment(db, customer, data)


@router.get("/shipments", response_model=List[ShipmentResponse])
def list_my_shipments(
    db: Session = Depends(get_db),
    customer: User = Depends(get_current_customer),
):
    return ShipmentService.list_customer_shipments(db, customer.id)


@router.get("/shipments/{shipment_id}", response_model=ShipmentResponse)
def get_shipment_details(
    shipment_id: str,
    db: Session = Depends(get_db),
    customer: User = Depends(get_current_customer),
):
    return ShipmentService.get_shipment_by_id(db, shipment_id, customer)


@router.post("/quotations/generate", response_model=QuotationCustomerResponse, status_code=status.HTTP_201_CREATED)
def generate_customer_quotation(
    data: QuotationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    quotation = QuotationService.create_quotation_from_route(db, current_user, data)
    return QuotationService.to_customer_response(quotation)


@router.get("/quotations", response_model=List[QuotationCustomerResponse])
def list_my_quotations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    quotations = QuotationService.list_customer_quotations(db, current_user.id)
    return [QuotationService.to_customer_response(q) for q in quotations]


@router.get("/quotations/{quotation_id}", response_model=QuotationDetailResponse)
def get_my_quotation_details(
    quotation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    quotation = QuotationService.get_quotation_by_id(db, quotation_id, current_user)
    return QuotationService.to_customer_detail_response(quotation)


@router.post("/quotations/{quotation_id}/accept", response_model=QuotationCustomerResponse)
def accept_my_quotation(
    quotation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    quotation = QuotationService.accept_quotation(db, quotation_id, current_user)
    return QuotationService.to_customer_response(quotation)


@router.post("/quotations/{quotation_id}/reject", response_model=QuotationCustomerResponse)
def reject_my_quotation(
    quotation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    quotation = QuotationService.reject_quotation(db, quotation_id, current_user)
    return QuotationService.to_customer_response(quotation)


@router.post("/shipments/{shipment_id}/confirm-booking", response_model=ShipmentResponse)
def confirm_my_shipment_booking(
    shipment_id: str,
    db: Session = Depends(get_db),
    customer: User = Depends(get_current_customer),
):
    return ShipmentService.confirm_booking(db, shipment_id, customer)

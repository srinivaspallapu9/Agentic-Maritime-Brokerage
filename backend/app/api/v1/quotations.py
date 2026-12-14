from typing import List
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.api.v1.deps import get_current_user
from app.models.user import User
from app.schemas.quotation import (
    QuotationCreate,
    QuotationCustomerResponse,
    QuotationDetailResponse,
)
from app.services.quotation_service import QuotationService

router = APIRouter(prefix="/quotations", tags=["Freight Quotations"])


@router.post("/", response_model=QuotationCustomerResponse, status_code=status.HTTP_201_CREATED)
def create_quotation(
    data: QuotationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    quotation = QuotationService.create_quotation_from_route(db, current_user, data)
    return QuotationService.to_customer_response(quotation)


@router.get("/", response_model=List[QuotationCustomerResponse])
def list_quotations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    quotations = QuotationService.list_customer_quotations(db, current_user.id)
    return [QuotationService.to_customer_response(q) for q in quotations]


@router.get("/{quotation_id}", response_model=QuotationDetailResponse)
def get_quotation(
    quotation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    quotation = QuotationService.get_quotation_by_id(db, quotation_id, current_user)
    return QuotationService.to_customer_detail_response(quotation)


@router.post("/{quotation_id}/accept", response_model=QuotationCustomerResponse)
def accept_quotation(
    quotation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    quotation = QuotationService.accept_quotation(db, quotation_id, current_user)
    return QuotationService.to_customer_response(quotation)


@router.get("/{quotation_id}/pdf")
def download_quotation_pdf(
    quotation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    pdf_bytes = QuotationService.export_quotation_pdf(db, quotation_id, current_user)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=FreightQuote_{quotation_id}.pdf"
        },
    )

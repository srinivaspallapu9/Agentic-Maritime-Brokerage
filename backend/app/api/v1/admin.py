from datetime import datetime
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, UploadFile, File, Response, status
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.api.v1.deps import get_current_admin
from app.models.user import User
from app.schemas.user import UserResponse
from app.schemas.shipment import ShipmentResponse, ShipmentUpdate
from app.schemas.quotation import QuotationAdminResponse
from app.schemas.dataset import RouteDatasetResponse, DatasetUploadResponse
from app.schemas.pricing import (
    PricingRecordCreate,
    PricingRecordUpdate,
    PricingRecordAdminResponse,
    PricingDirectoryPageResponse,
    PricingValidationReport,
    MarginPolicyResponse,
    MarginPolicyUpdate,
)
from app.schemas.audit import AuditLogResponse
from app.services.admin_service import AdminService
from app.services.dataset_service import DatasetService
from app.services.pricing_service import PricingService
from app.services.shipment_service import ShipmentService
from app.services.quotation_service import QuotationService

router = APIRouter(prefix="/admin", tags=["Admin Portal"])


@router.get("/dashboard", response_model=Dict[str, Any])
def get_admin_dashboard(
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return AdminService.get_dashboard_metrics(db, date_from=date_from, date_to=date_to)


@router.get("/customers", response_model=List[UserResponse])
def list_customers(
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return AdminService.list_customers(db)


@router.put("/customers/{customer_id}/status", response_model=UserResponse)
def update_customer_status(
    customer_id: str,
    is_active: bool,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return AdminService.update_customer_status(db, customer_id, is_active, admin)


@router.post("/routes/upload", response_model=DatasetUploadResponse, status_code=status.HTTP_201_CREATED)
def upload_route_dataset(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    dataset, count = DatasetService.upload_dataset(db, file, admin)
    return {
        "dataset": dataset,
        "message": f"Successfully uploaded and activated dataset version {dataset.version}.",
        "validation_status": "PASSED",
        "total_valid_records": count,
    }


@router.get("/routes/datasets", response_model=List[RouteDatasetResponse])
def list_datasets(
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return DatasetService.list_datasets(db)


@router.post("/routes/datasets/{dataset_id}/activate", response_model=RouteDatasetResponse)
def activate_dataset(
    dataset_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return DatasetService.activate_dataset(db, dataset_id, admin)


@router.get("/shipments", response_model=List[ShipmentResponse])
def list_all_shipments(
    status_filter: Optional[str] = None,
    origin: Optional[str] = None,
    destination: Optional[str] = None,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return ShipmentService.list_all_shipments(db, status_filter, origin, destination)


@router.put("/shipments/{shipment_id}/status", response_model=ShipmentResponse)
def update_shipment_status_admin(
    shipment_id: str,
    new_status: str,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return ShipmentService.update_shipment_status(db, shipment_id, new_status, admin)


@router.post("/shipments/{shipment_id}/confirm-booking", response_model=ShipmentResponse)
def confirm_shipment_booking_admin(
    shipment_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return ShipmentService.confirm_booking(db, shipment_id, admin)


@router.get("/quotations", response_model=List[QuotationAdminResponse])
def list_all_quotations(
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    quotations = QuotationService.list_all_quotations(db)
    return [QuotationService.to_admin_response(q) for q in quotations]


@router.get("/quotations/{quotation_id}/financial-breakdown", response_model=QuotationAdminResponse)
def get_quotation_financial_breakdown(
    quotation_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    quotation = QuotationService.get_quotation_by_id(db, quotation_id, admin)
    return QuotationService.to_admin_response(quotation)


# ==================== PRICING & MARGIN MANAGEMENT ====================

@router.get("/pricing", response_model=List[PricingRecordAdminResponse])
def list_pricing_records(
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return PricingService.list_pricing_records(db)


@router.get("/pricing/directory", response_model=PricingDirectoryPageResponse)
def list_pricing_directory(
    search: Optional[str] = None,
    pricing_source: Optional[str] = None,
    requires_review: Optional[bool] = None,
    page: int = 1,
    page_size: int = 25,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return PricingService.list_pricing_directory(
        db=db,
        search=search,
        pricing_source=pricing_source,
        requires_review=requires_review,
        page=page,
        page_size=page_size,
    )


@router.get("/pricing/export")
def export_pricing_csv(
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    csv_text = PricingService.export_pricing_csv(db)
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=pricing_coverage_export.csv"},
    )


@router.post("/pricing/sync-coverage", response_model=Dict[str, int])
def sync_pricing_coverage(
    recalculate_estimates: bool = False,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return PricingService.backfill_reference_estimates(
        db=db,
        admin_user=admin,
        recalculate_existing_estimates=recalculate_estimates,
    )


@router.get("/pricing/validate", response_model=PricingValidationReport)
def validate_pricing_records(
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return PricingService.validate_against_routes(db)


@router.post("/pricing", response_model=PricingRecordAdminResponse, status_code=status.HTTP_201_CREATED)
def create_pricing_record(
    data: PricingRecordCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return PricingService.create_pricing_record(db, data, admin)


@router.post("/pricing/upload", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def upload_pricing_dataset(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    count, message = PricingService.upload_pricing_csv(db, file, admin)
    return {"records_processed": count, "message": message, "validation_status": "PASSED"}


@router.put("/pricing/{pricing_id}", response_model=PricingRecordAdminResponse)
def update_pricing_record(
    pricing_id: str,
    data: PricingRecordUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return PricingService.update_pricing_record(db, pricing_id, data, admin)


@router.get("/margin-policy", response_model=MarginPolicyResponse)
def get_margin_policy(
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return PricingService.get_or_create_margin_policy(db)


@router.put("/margin-policy", response_model=MarginPolicyResponse)
def update_margin_policy(
    data: MarginPolicyUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return PricingService.update_margin_policy(db, data, admin)


@router.get("/audit-logs", response_model=List[AuditLogResponse])
def list_audit_logs(
    limit: int = 100,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    return AdminService.list_audit_logs(db, limit)

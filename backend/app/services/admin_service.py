from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from fastapi import HTTPException
from app.models.user import User, UserRole
from app.models.shipment import ShipmentRequest, ShipmentStatus
from app.models.quotation import Quotation, QuotationStatus
from app.models.dataset import RouteDataset
from app.models.pricing import PricingRecord, MarginPolicy, PricingSourceType
from app.models.audit_log import AuditLog
from app.services.audit_service import AuditService
from app.services.pricing_service import PricingService


class AdminService:
    @staticmethod
    def get_dashboard_metrics(
        db: Session,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        PricingService._ensure_seeded(db)
        total_customers = db.query(func.count(User.id)).filter(User.role == UserRole.CUSTOMER.value).scalar() or 0

        ship_filter = []
        quote_filter = []
        if date_from is not None:
            ship_filter.append(ShipmentRequest.created_at >= date_from)
            quote_filter.append(Quotation.created_at >= date_from)
        if date_to is not None:
            ship_filter.append(ShipmentRequest.created_at <= date_to)
            quote_filter.append(Quotation.created_at <= date_to)

        total_shipments = db.query(func.count(ShipmentRequest.id)).filter(*ship_filter).scalar() or 0
        total_quotations = db.query(func.count(Quotation.id)).filter(*quote_filter).scalar() or 0
        total_revenue_potential = db.query(func.sum(Quotation.estimated_total_usd)).filter(*quote_filter).scalar() or 0.0
        total_operating_cost = db.query(func.sum(Quotation.operating_cost_usd)).filter(*quote_filter).scalar() or 0.0
        total_expected_profit = db.query(func.sum(Quotation.expected_profit_usd)).filter(*quote_filter).scalar() or 0.0
        avg_margin = db.query(func.avg(Quotation.actual_margin_percent)).filter(*quote_filter).scalar() or 0.0

        active_dataset = db.query(RouteDataset).filter(RouteDataset.is_active == True).first()
        active_routes_count = active_dataset.valid_records if active_dataset else 0

        active_pricing = db.query(PricingRecord).filter(PricingRecord.is_active == True).all()
        active_pricing_count = len(active_pricing)
        verified_pricing_count = sum(
            1 for r in active_pricing if r.pricing_source == PricingSourceType.VERIFIED_TARIFF.value and not r.is_estimated
        )
        estimated_pricing_count = sum(
            1 for r in active_pricing if r.is_estimated or r.pricing_source == PricingSourceType.REFERENCE_ESTIMATE.value
        )
        review_count = db.query(func.count(PricingRecord.id)).filter(PricingRecord.requires_admin_review == True).scalar() or 0
        policy = PricingService.get_or_create_margin_policy(db)

        # Shipment Pipeline breakdown (exact lifecycle keys)
        raw_ship_counts = dict(
            db.query(ShipmentRequest.status, func.count(ShipmentRequest.id))
            .filter(*ship_filter)
            .group_by(ShipmentRequest.status)
            .all()
        )
        shipment_stats: Dict[str, int] = {
            ShipmentStatus.PENDING.value: int(raw_ship_counts.get(ShipmentStatus.PENDING.value, 0)),
            ShipmentStatus.QUOTED.value: int(raw_ship_counts.get(ShipmentStatus.QUOTED.value, 0)),
            ShipmentStatus.BOOKED.value: int(raw_ship_counts.get(ShipmentStatus.BOOKED.value, 0)),
            ShipmentStatus.IN_TRANSIT.value: int(raw_ship_counts.get(ShipmentStatus.IN_TRANSIT.value, 0)),
            ShipmentStatus.DELIVERED.value: int(
                raw_ship_counts.get(ShipmentStatus.DELIVERED.value, 0) + raw_ship_counts.get("COMPLETED", 0)
            ),
            ShipmentStatus.CANCELLED.value: int(raw_ship_counts.get(ShipmentStatus.CANCELLED.value, 0)),
        }

        # Separate Quotation Pipeline breakdown (GENERATED includes historical ISSUED rows)
        raw_quote_counts = dict(
            db.query(Quotation.status, func.count(Quotation.id))
            .filter(*quote_filter)
            .group_by(Quotation.status)
            .all()
        )
        quotation_stats: Dict[str, int] = {
            QuotationStatus.GENERATED.value: int(
                raw_quote_counts.get(QuotationStatus.GENERATED.value, 0) + raw_quote_counts.get("ISSUED", 0)
            ),
            QuotationStatus.ACCEPTED.value: int(raw_quote_counts.get(QuotationStatus.ACCEPTED.value, 0)),
            QuotationStatus.REJECTED.value: int(raw_quote_counts.get(QuotationStatus.REJECTED.value, 0)),
            QuotationStatus.EXPIRED.value: int(raw_quote_counts.get(QuotationStatus.EXPIRED.value, 0)),
        }

        return {
            "total_customers": total_customers,
            "total_shipments": total_shipments,
            "total_quotations": total_quotations,
            "total_quoted_revenue_usd": round(float(total_revenue_potential), 2),
            "total_operating_cost_usd": round(float(total_operating_cost), 2),
            "total_expected_profit_usd": round(float(total_expected_profit), 2),
            "average_margin_percent": round(float(avg_margin), 2),
            "active_pricing_records_count": active_pricing_count,
            "verified_pricing_records_count": verified_pricing_count,
            "estimated_pricing_records_count": estimated_pricing_count,
            "records_requiring_review_count": review_count,
            "min_margin_policy_percent": float(policy.min_margin_percent),
            "max_margin_policy_percent": float(policy.max_margin_percent) if policy.max_margin_percent is not None else None,
            "active_dataset_version": active_dataset.version if active_dataset else "None",
            "active_routes_count": active_routes_count,
            "shipment_breakdown": shipment_stats,
            "quotation_breakdown": quotation_stats,
        }

    @staticmethod
    def list_customers(db: Session) -> List[User]:
        return (
            db.query(User)
            .filter(User.role == UserRole.CUSTOMER.value)
            .order_by(User.created_at.desc())
            .all()
        )

    @staticmethod
    def update_customer_status(
        db: Session,
        customer_id: str,
        is_active: bool,
        admin_user: User,
    ) -> User:
        customer = db.query(User).filter(User.id == customer_id, User.role == UserRole.CUSTOMER.value).first()
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found.")

        old_status = customer.is_active
        customer.is_active = is_active
        db.commit()
        db.refresh(customer)

        AuditService.log(
            db=db,
            action="UPDATE_CUSTOMER_STATUS",
            resource_type="USER",
            resource_id=customer.id,
            user_id=admin_user.id,
            user_email=admin_user.email,
            details={"old_active": old_status, "new_active": is_active},
        )
        return customer

    @staticmethod
    def list_audit_logs(db: Session, limit: int = 100) -> List[AuditLog]:
        return (
            db.query(AuditLog)
            .order_by(AuditLog.created_at.desc())
            .limit(limit)
            .all()
        )

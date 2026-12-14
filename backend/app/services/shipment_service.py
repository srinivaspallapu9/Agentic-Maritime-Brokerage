from typing import List, Optional, Dict, Set
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.shipment import ShipmentRequest, ShipmentStatus
from app.models.quotation import Quotation, QuotationStatus
from app.models.user import User, UserRole
from app.schemas.shipment import ShipmentCreate
from app.services.audit_service import AuditService

ALLOWED_ADMIN_SHIPMENT_TRANSITIONS: Dict[str, Set[str]] = {
    ShipmentStatus.PENDING.value: {ShipmentStatus.CANCELLED.value},
    ShipmentStatus.QUOTED.value: {ShipmentStatus.CANCELLED.value},
    ShipmentStatus.BOOKED.value: {ShipmentStatus.IN_TRANSIT.value, ShipmentStatus.CANCELLED.value},
    ShipmentStatus.IN_TRANSIT.value: {ShipmentStatus.DELIVERED.value},
    ShipmentStatus.DELIVERED.value: set(),
    ShipmentStatus.CANCELLED.value: set(),
}


class ShipmentService:
    @staticmethod
    def create_shipment(db: Session, customer: User, data: ShipmentCreate) -> ShipmentRequest:
        shipment = ShipmentRequest(
            customer_id=customer.id,
            origin=data.origin.strip(),
            destination=data.destination.strip(),
            cargo_type=data.cargo_type,
            container_type=data.container_type,
            container_quantity=data.container_quantity,
            cargo_weight=data.cargo_weight,
            departure_date=data.departure_date,
            priority=data.priority,
            special_instructions=data.special_instructions.strip() if data.special_instructions else None,
            status=ShipmentStatus.PENDING.value,
        )
        db.add(shipment)
        db.commit()
        db.refresh(shipment)

        AuditService.log(
            db=db,
            action="CREATE_SHIPMENT",
            resource_type="SHIPMENT",
            resource_id=shipment.id,
            user_id=customer.id,
            user_email=customer.email,
            details={
                "origin": shipment.origin,
                "destination": shipment.destination,
                "quantity": shipment.container_quantity,
                "priority": shipment.priority,
            },
        )
        return shipment

    @staticmethod
    def get_shipment_by_id(db: Session, shipment_id: str, current_user: User) -> ShipmentRequest:
        shipment = db.query(ShipmentRequest).filter(ShipmentRequest.id == shipment_id).first()
        if not shipment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Shipment with ID {shipment_id} not found.",
            )
        if current_user.role != UserRole.ADMIN.value and shipment.customer_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to view or manage this shipment.",
            )
        return shipment

    @staticmethod
    def list_customer_shipments(db: Session, customer_id: str) -> List[ShipmentRequest]:
        return (
            db.query(ShipmentRequest)
            .filter(ShipmentRequest.customer_id == customer_id)
            .order_by(ShipmentRequest.created_at.desc())
            .all()
        )

    @staticmethod
    def list_all_shipments(
        db: Session,
        status_filter: Optional[str] = None,
        origin: Optional[str] = None,
        destination: Optional[str] = None,
    ) -> List[ShipmentRequest]:
        query = db.query(ShipmentRequest)
        if status_filter:
            query = query.filter(ShipmentRequest.status == status_filter)
        if origin:
            query = query.filter(ShipmentRequest.origin.ilike(f"%{origin.strip()}%"))
        if destination:
            query = query.filter(ShipmentRequest.destination.ilike(f"%{destination.strip()}%"))
        return query.order_by(ShipmentRequest.created_at.desc()).all()

    @staticmethod
    def confirm_booking(db: Session, shipment_id: str, user: User) -> ShipmentRequest:
        """
        Transitions shipment from QUOTED -> BOOKED ONLY when an ACCEPTED quotation exists
        and an explicit booking confirmation action is invoked.
        """
        shipment = ShipmentService.get_shipment_by_id(db, shipment_id, user)
        if shipment.status == ShipmentStatus.BOOKED.value:
            return shipment
        if shipment.status != ShipmentStatus.QUOTED.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot confirm booking: shipment status is '{shipment.status}', expected 'QUOTED'.",
            )

        accepted_quote = (
            db.query(Quotation)
            .filter(
                Quotation.shipment_id == shipment.id,
                Quotation.status == QuotationStatus.ACCEPTED.value,
            )
            .first()
        )
        if not accepted_quote:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Booking confirmation requires an ACCEPTED quotation for this shipment.",
            )

        old_status = shipment.status
        shipment.status = ShipmentStatus.BOOKED.value
        db.commit()
        db.refresh(shipment)

        AuditService.log(
            db=db,
            action="CONFIRM_SHIPMENT_BOOKING",
            resource_type="SHIPMENT",
            resource_id=shipment.id,
            user_id=user.id,
            user_email=user.email,
            details={"old_status": old_status, "new_status": shipment.status, "quotation_id": accepted_quote.id},
        )
        return shipment

    @staticmethod
    def update_shipment_status(
        db: Session,
        shipment_id: str,
        new_status: str,
        user: User,
    ) -> ShipmentRequest:
        shipment = db.query(ShipmentRequest).filter(ShipmentRequest.id == shipment_id).first()
        if not shipment:
            raise HTTPException(status_code=404, detail="Shipment not found")

        target = new_status.strip().upper()
        allowed = ALLOWED_ADMIN_SHIPMENT_TRANSITIONS.get(shipment.status, set())
        if target not in allowed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid shipment transition '{shipment.status}' -> '{target}'. Allowed: {sorted(allowed) or 'None'}.",
            )

        old_status = shipment.status
        shipment.status = target
        db.commit()
        db.refresh(shipment)

        AuditService.log(
            db=db,
            action="UPDATE_SHIPMENT_STATUS",
            resource_type="SHIPMENT",
            resource_id=shipment.id,
            user_id=user.id,
            user_email=user.email,
            details={"old_status": old_status, "new_status": target},
        )
        return shipment

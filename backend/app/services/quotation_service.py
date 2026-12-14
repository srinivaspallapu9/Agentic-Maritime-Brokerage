import uuid
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from typing import List, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.quotation import Quotation, QuotationRoute, QuotationStatus
from app.models.shipment import ShipmentRequest, ShipmentStatus
from app.models.user import User, UserRole
from app.models.dataset import RouteDataset, DatasetRoute
from app.schemas.quotation import (
    QuotationCreate,
    QuotationCustomerResponse,
    QuotationDetailResponse,
    QuotationAdminResponse,
    QuotationRouteSchema,
)
from app.agents.route_agent.agent import RouteOptimizationAgent, NoRouteFoundException
from app.agents.route_agent.loader import RouteDatasetLoader
from app.agents.route_agent.matcher import normalize_port_name
from app.agents.route_agent.schemas import RouteOptimizationRequest
from app.agents.pricing_agent.pricing_agent import PricingIntelligenceAgent
from app.agents.pricing_agent.pricing_models import PricingRequest, PricingStatus
from app.agents.margin_agent.margin_agent import MarginOptimizationAgent
from app.agents.margin_agent.margin_models import MarginRequest, MarginStatus
from app.services.currency_service import CurrencyService
from app.services.pricing_service import PricingService
from app.utils.pdf import generate_quotation_pdf
from app.services.audit_service import AuditService


class QuotationService:
    @staticmethod
    def generate_quotation_number() -> str:
        unique_suffix = uuid.uuid4().hex[:6].upper()
        now = datetime.now(timezone.utc)
        return f"FQ-{now.strftime('%Y%m%d')}-{unique_suffix}"

    @staticmethod
    def _resolve_customer_display_currency(customer: User, requested_currency: Optional[str] = None) -> str:
        if requested_currency and requested_currency.strip():
            return requested_currency.strip().upper()
        if getattr(customer, "preferred_currency", None) and customer.preferred_currency.strip().upper() != "USD":
            return customer.preferred_currency.strip().upper()
        if getattr(customer, "country", None):
            return CurrencyService.resolve_currency_for_country(customer.country)
        return (getattr(customer, "preferred_currency", None) or "USD").strip().upper()

    @staticmethod
    def to_customer_response(quotation: Quotation) -> QuotationCustomerResponse:
        shipment = quotation.shipment
        selected_route = next(
            (r for r in (quotation.routes or []) if r.route_id == quotation.selected_route_id),
            None,
        )
        selling_usd = float(quotation.selling_price_usd) if quotation.selling_price_usd is not None else float(quotation.estimated_total_usd)
        orig_amount = float(quotation.original_amount) if quotation.original_amount is not None else selling_usd
        conv_amount = float(quotation.converted_amount) if quotation.converted_amount is not None else orig_amount

        return QuotationCustomerResponse(
            id=quotation.id,
            quote_number=quotation.quote_number,
            shipment_id=quotation.shipment_id,
            customer_id=quotation.customer_id,
            status=quotation.status,
            selected_route_id=quotation.selected_route_id,
            strategy_used=quotation.strategy_used,
            origin=shipment.origin if shipment else (selected_route.origin if selected_route else None),
            destination=shipment.destination if shipment else (selected_route.destination if selected_route else None),
            distance_nm=selected_route.distance_nm if selected_route else None,
            transshipments=selected_route.transshipments if selected_route else None,
            route_type=selected_route.route_type if selected_route else None,
            container_type=shipment.container_type if shipment else None,
            container_quantity=quotation.container_quantity,
            cargo_weight_kg=shipment.cargo_weight if shipment else None,
            weight_validation_status=quotation.weight_validation_status,
            transit_days=quotation.transit_days,
            estimated_total_usd=selling_usd,
            base_currency=quotation.base_currency or "USD",
            display_currency=quotation.display_currency or quotation.currency or "USD",
            original_amount=orig_amount,
            exchange_rate=float(quotation.exchange_rate) if quotation.exchange_rate is not None else 1.0,
            converted_amount=conv_amount,
            exchange_rate_source=quotation.exchange_rate_source,
            fx_data_status=getattr(quotation, "fx_data_status", "USD_BASE") or "USD_BASE",
            exchange_rate_timestamp=quotation.exchange_rate_timestamp,
            currency=quotation.display_currency or quotation.currency or "USD",
            trade_off_explanation=quotation.trade_off_explanation,
            valid_until=quotation.valid_until,
            created_at=quotation.created_at,
            is_snapshot_locked=bool(quotation.is_snapshot_locked),
        )

    @staticmethod
    def to_customer_detail_response(quotation: Quotation) -> QuotationDetailResponse:
        base = QuotationService.to_customer_response(quotation)
        routes_safe = [
            QuotationRouteSchema(
                id=r.id,
                route_id=r.route_id,
                origin=r.origin,
                destination=r.destination,
                distance_nm=r.distance_nm,
                transit_days=r.transit_days,
                transshipments=r.transshipments,
                route_type=r.route_type,
                route_score=r.route_score,
                is_cheapest=r.is_cheapest,
                is_fastest=r.is_fastest,
                is_balanced=r.is_balanced,
            )
            for r in (quotation.routes or [])
        ]
        return QuotationDetailResponse(**base.model_dump(), routes=routes_safe)

    @staticmethod
    def to_admin_response(quotation: Quotation) -> QuotationAdminResponse:
        shipment = quotation.shipment
        customer = quotation.customer
        return QuotationAdminResponse(
            id=quotation.id,
            quote_number=quotation.quote_number,
            shipment_id=quotation.shipment_id,
            customer_id=quotation.customer_id,
            customer_email=customer.email if customer else None,
            customer_name=customer.full_name if customer else None,
            origin=shipment.origin if shipment else None,
            destination=shipment.destination if shipment else None,
            status=quotation.status,
            selected_route_id=quotation.selected_route_id,
            strategy_used=quotation.strategy_used,
            container_quantity=quotation.container_quantity,
            transit_days=quotation.transit_days,
            pricing_record_id=quotation.pricing_record_id,
            base_freight_usd=float(quotation.base_freight_usd),
            fuel_surcharge_usd=float(quotation.fuel_surcharge_usd) if quotation.fuel_surcharge_usd is not None else None,
            port_charge_usd=float(quotation.port_charge_usd) if quotation.port_charge_usd is not None else None,
            risk_surcharge_usd=float(quotation.risk_surcharge_usd) if quotation.risk_surcharge_usd is not None else None,
            demand_factor=float(quotation.demand_factor) if quotation.demand_factor is not None else None,
            operating_cost_usd=float(quotation.operating_cost_usd) if quotation.operating_cost_usd is not None else None,
            target_margin_percent=float(quotation.target_margin_percent) if quotation.target_margin_percent is not None else None,
            actual_margin_percent=float(quotation.actual_margin_percent) if quotation.actual_margin_percent is not None else None,
            selling_price_usd=float(quotation.selling_price_usd) if quotation.selling_price_usd is not None else float(quotation.estimated_total_usd),
            expected_profit_usd=float(quotation.expected_profit_usd) if quotation.expected_profit_usd is not None else None,
            estimated_total_usd=float(quotation.estimated_total_usd),
            base_currency=quotation.base_currency or "USD",
            display_currency=quotation.display_currency or quotation.currency or "USD",
            original_amount=float(quotation.original_amount) if quotation.original_amount is not None else float(quotation.estimated_total_usd),
            exchange_rate=float(quotation.exchange_rate) if quotation.exchange_rate is not None else 1.0,
            converted_amount=float(quotation.converted_amount) if quotation.converted_amount is not None else float(quotation.estimated_total_usd),
            exchange_rate_source=quotation.exchange_rate_source,
            fx_data_status=getattr(quotation, "fx_data_status", "USD_BASE") or "USD_BASE",
            exchange_rate_timestamp=quotation.exchange_rate_timestamp,
            weight_validation_status=quotation.weight_validation_status,
            pricing_explanation=quotation.pricing_explanation,
            trade_off_explanation=quotation.trade_off_explanation,
            valid_until=quotation.valid_until,
            created_at=quotation.created_at,
            is_snapshot_locked=bool(quotation.is_snapshot_locked),
        )

    @staticmethod
    def create_quotation_from_route(
        db: Session,
        customer: User,
        data: QuotationCreate,
        rate_override: Optional[Decimal] = None,
    ) -> Quotation:
        """
        Unified Module 1 + Module 2 Quotation Orchestration:
        1. Validate customer shipment request & lifecycle status
        2. Verify optional expected lane and active dataset version match
        3. Execute Module 1 Route Optimization Agent over active DB dataset
        4. Validate selected route candidate strictly (no silent fallback)
        5. Execute Pricing Intelligence Agent -> adjusted operating cost
        6. Execute Margin Optimization Agent -> selling price, profit, actual margin
        7. Execute Currency Conversion Service -> display currency snapshot
        8. Persist quotation & snapshots atomically in PostgreSQL
        """
        # 1. Fetch and authorize shipment
        shipment = db.query(ShipmentRequest).filter(ShipmentRequest.id == data.shipment_id).first()
        if not shipment:
            raise HTTPException(status_code=404, detail=f"Shipment {data.shipment_id} not found.")

        if customer.role != UserRole.ADMIN.value and shipment.customer_id != customer.id:
            raise HTTPException(status_code=403, detail="Not authorized to create quotation for this shipment.")

        if shipment.status in (
            ShipmentStatus.BOOKED.value,
            ShipmentStatus.IN_TRANSIT.value,
            ShipmentStatus.DELIVERED.value,
            ShipmentStatus.CANCELLED.value,
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Cannot generate quotation for shipment in status '{shipment.status}'.",
            )

        # 2. Verify lane alignment if caller provided expected_origin / expected_destination
        if data.expected_origin and data.expected_destination:
            exp_o = normalize_port_name(data.expected_origin).lower()
            exp_d = normalize_port_name(data.expected_destination).lower()
            ship_o = normalize_port_name(shipment.origin).lower()
            ship_d = normalize_port_name(shipment.destination).lower()
            if exp_o != ship_o or exp_d != ship_d:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"Corridor mismatch: selected route was evaluated for {data.expected_origin} -> {data.expected_destination}, "
                        f"but shipment {shipment.id[:8]} is for {shipment.origin} -> {shipment.destination}. Re-evaluate the corridor first."
                    ),
                )

        # Ensure active dataset is loaded cleanly & verify dataset version if supplied
        RouteDatasetLoader.get_instance().load_active_dataset(db=db)
        active_version = RouteDatasetLoader.get_instance().get_version()
        if data.expected_dataset_version and data.expected_dataset_version != active_version:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Dataset version mismatch: route was evaluated under '{data.expected_dataset_version}', "
                    f"while active dataset is '{active_version}'. Please re-evaluate the corridor."
                ),
            )

        # 3. Execute Route Optimization Agent
        opt_req = RouteOptimizationRequest(
            origin=shipment.origin,
            destination=shipment.destination,
            container_quantity=shipment.container_quantity,
            cargo_weight=shipment.cargo_weight,
            priority_preference=data.strategy_used,
        )
        try:
            result = RouteOptimizationAgent.optimize_route(opt_req, db=db)
        except NoRouteFoundException as exc:
            raise HTTPException(status_code=404, detail=str(exc))

        if not result.candidates:
            raise HTTPException(
                status_code=404,
                detail=f"No maritime routes found between {shipment.origin} and {shipment.destination} to generate a quote.",
            )

        # 4. Validate selected route strictly against discovered candidates (never silently substitute)
        selected_candidate = next(
            (c for c in result.candidates if c.route_id == data.selected_route_id),
            None,
        )
        if not selected_candidate:
            available_ids = ", ".join(c.route_id for c in result.candidates)
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Selected route ID {data.selected_route_id} does not match any discovered candidates for "
                    f"{shipment.origin} -> {shipment.destination} (dataset {active_version}). "
                    f"Available candidate IDs: {available_ids}."
                ),
            )

        # Ensure pricing & margin policy are initialized in DB
        PricingService._ensure_seeded(db)
        PricingService.get_or_create_margin_policy(db)

        # 5. Execute Pricing Intelligence Agent
        pricing_req = PricingRequest(
            shipment_id=shipment.id,
            route_id=selected_candidate.route_id,
            origin=selected_candidate.origin,
            destination=selected_candidate.destination,
            cargo_type=shipment.cargo_type,
            cargo_weight_kg=float(shipment.cargo_weight),
            container_type=shipment.container_type,
            container_quantity=shipment.container_quantity,
            base_freight_usd=Decimal(str(selected_candidate.base_freight_usd)),
        )
        pricing_res = PricingIntelligenceAgent.evaluate_pricing(pricing_req, db=db)

        if pricing_res.pricing_status != PricingStatus.SUCCESS or pricing_res.target_margin_percent is None:
            status_code = (
                status.HTTP_404_NOT_FOUND
                if pricing_res.pricing_status == PricingStatus.ROUTE_NOT_FOUND
                else status.HTTP_422_UNPROCESSABLE_ENTITY
            )
            raise HTTPException(
                status_code=status_code,
                detail=f"[{pricing_res.pricing_status.value}] {pricing_res.error_message or 'Pricing calculation failed.'}",
            )

        # 6. Execute Margin Optimization Agent
        margin_req = MarginRequest(
            route_id=selected_candidate.route_id,
            pricing_id=pricing_res.pricing_id,
            adjusted_operating_cost_usd=pricing_res.adjusted_operating_cost_usd,
            target_margin_percent=pricing_res.target_margin_percent,
            container_quantity=shipment.container_quantity,
        )
        margin_res = MarginOptimizationAgent.optimize_margin(margin_req, db=db)

        if margin_res.margin_status != MarginStatus.SUCCESS:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"[{margin_res.margin_status.value}] {margin_res.error_message or 'Margin optimization failed.'}",
            )

        # 7. Execute Currency Conversion Service
        shipment_owner = shipment.customer or customer
        target_curr = QuotationService._resolve_customer_display_currency(
            shipment_owner, requested_currency=data.target_currency
        )
        fx_res = CurrencyService.convert_usd_amount(
            usd_amount=margin_res.recommended_selling_price_usd,
            target_currency=target_curr,
            rate_override=rate_override,
            fallback_to_usd_on_error=True,
        )

        # 8. Transactionally persist quotation & calculation snapshots
        quote_num = QuotationService.generate_quotation_number()
        valid_until = datetime.now(timezone.utc) + timedelta(days=30)
        provenance_note = (
            "[Pricing Provenance: VERIFIED_TARIFF]"
            if not pricing_res.is_estimated
            else f"[Pricing Provenance: REFERENCE_ESTIMATE ({pricing_res.methodology_version or 'M2-EST-v1.0'})]"
        )

        try:
            quotation = Quotation(
                quote_number=quote_num,
                shipment_id=shipment.id,
                customer_id=shipment.customer_id,
                status=QuotationStatus.GENERATED.value,
                selected_route_id=selected_candidate.route_id,
                strategy_used=data.strategy_used,
                base_freight_usd=float(selected_candidate.base_freight_usd),
                container_quantity=shipment.container_quantity,
                estimated_total_usd=float(margin_res.recommended_selling_price_usd),
                transit_days=selected_candidate.transit_days,
                currency=fx_res.display_currency,
                trade_off_explanation=data.trade_off_explanation or result.trade_off_explanation,
                valid_until=valid_until,
                # Module 2 internal & currency snapshots
                pricing_record_id=pricing_res.pricing_id,
                fuel_surcharge_usd=pricing_res.fuel_surcharge_usd,
                port_charge_usd=pricing_res.port_charge_usd,
                risk_surcharge_usd=pricing_res.risk_surcharge_usd,
                demand_factor=pricing_res.demand_factor,
                operating_cost_usd=pricing_res.adjusted_operating_cost_usd,
                target_margin_percent=margin_res.target_margin_percent,
                actual_margin_percent=margin_res.actual_margin_percent,
                selling_price_usd=margin_res.recommended_selling_price_usd,
                expected_profit_usd=margin_res.expected_profit_usd,
                weight_validation_status=pricing_res.weight_validation_status,
                pricing_explanation=f"{provenance_note} {pricing_res.calculation_explanation} {margin_res.explanation}".strip(),
                base_currency=fx_res.base_currency,
                display_currency=fx_res.display_currency,
                original_amount=fx_res.original_amount,
                exchange_rate=fx_res.exchange_rate,
                converted_amount=fx_res.converted_amount,
                exchange_rate_source=fx_res.exchange_rate_source,
                fx_data_status=fx_res.fx_data_status,
                exchange_rate_timestamp=fx_res.exchange_rate_timestamp,
                is_snapshot_locked=False,
            )
            db.add(quotation)
            db.flush()

            for c in result.candidates:
                q_route = QuotationRoute(
                    quotation_id=quotation.id,
                    route_id=c.route_id,
                    origin=c.origin,
                    destination=c.destination,
                    distance_nm=c.distance_nm,
                    transit_days=c.transit_days,
                    transshipments=c.transshipments,
                    route_type=c.route_type,
                    base_freight_usd=c.base_freight_usd,
                    estimated_total_usd=c.estimated_total_usd,
                    route_score=c.score,
                    is_cheapest="true" if c.is_cheapest else "false",
                    is_fastest="true" if c.is_fastest else "false",
                    is_balanced="true" if c.is_balanced else "false",
                )
                db.add(q_route)

            shipment.status = ShipmentStatus.QUOTED.value
            db.commit()
            db.refresh(quotation)
        except Exception as exc:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to persist quotation transactionally: {exc}",
            )

        AuditService.log(
            db=db,
            action="CREATE_QUOTATION",
            resource_type="QUOTATION",
            resource_id=quotation.id,
            user_id=customer.id,
            user_email=customer.email,
            details={
                "quote_number": quotation.quote_number,
                "selected_route": quotation.selected_route_id,
                "pricing_id": pricing_res.pricing_id,
                "pricing_source": pricing_res.pricing_source,
                "selling_price_usd": float(margin_res.recommended_selling_price_usd),
                "display_currency": fx_res.display_currency,
                "converted_amount": float(fx_res.converted_amount),
                "fx_data_status": fx_res.fx_data_status,
            },
        )
        return quotation

    @staticmethod
    def accept_quotation(db: Session, quotation_id: str, current_user: User) -> Quotation:
        quotation = QuotationService.get_quotation_by_id(db, quotation_id, current_user)
        now = datetime.now(timezone.utc)
        valid_until = quotation.valid_until
        if valid_until is not None and valid_until.tzinfo is None:
            valid_until = valid_until.replace(tzinfo=timezone.utc)
        if valid_until is not None and now > valid_until:
            quotation.status = QuotationStatus.EXPIRED.value
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Quotation {quotation.quote_number} has expired and cannot be accepted.",
            )

        if quotation.status == QuotationStatus.REJECTED.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Quotation {quotation.quote_number} was rejected and cannot be accepted.",
            )

        if quotation.status == QuotationStatus.ACCEPTED.value and quotation.is_snapshot_locked:
            return quotation

        quotation.status = QuotationStatus.ACCEPTED.value
        quotation.is_snapshot_locked = True
        db.commit()
        db.refresh(quotation)

        AuditService.log(
            db=db,
            action="ACCEPT_QUOTATION",
            resource_type="QUOTATION",
            resource_id=quotation.id,
            user_id=current_user.id,
            user_email=current_user.email,
            details={"quote_number": quotation.quote_number, "snapshot_locked": True},
        )
        return quotation

    @staticmethod
    def reject_quotation(db: Session, quotation_id: str, current_user: User) -> Quotation:
        quotation = QuotationService.get_quotation_by_id(db, quotation_id, current_user)
        if quotation.is_snapshot_locked or quotation.status == QuotationStatus.ACCEPTED.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Accepted quotation snapshot is locked and cannot be rejected.",
            )
        quotation.status = QuotationStatus.REJECTED.value
        db.commit()
        db.refresh(quotation)

        AuditService.log(
            db=db,
            action="REJECT_QUOTATION",
            resource_type="QUOTATION",
            resource_id=quotation.id,
            user_id=current_user.id,
            user_email=current_user.email,
            details={"quote_number": quotation.quote_number},
        )
        return quotation

    @staticmethod
    def get_quotation_by_id(db: Session, quotation_id: str, current_user: User) -> Quotation:
        quotation = db.query(Quotation).filter(Quotation.id == quotation_id).first()
        if not quotation:
            raise HTTPException(status_code=404, detail="Quotation not found.")
        if current_user.role != UserRole.ADMIN.value and quotation.customer_id != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized to view this quotation.")
        return quotation

    @staticmethod
    def list_customer_quotations(db: Session, customer_id: str) -> List[Quotation]:
        return (
            db.query(Quotation)
            .filter(Quotation.customer_id == customer_id)
            .order_by(Quotation.created_at.desc())
            .all()
        )

    @staticmethod
    def list_all_quotations(db: Session) -> List[Quotation]:
        return db.query(Quotation).order_by(Quotation.created_at.desc()).all()

    @staticmethod
    def export_quotation_pdf(db: Session, quotation_id: str, current_user: User) -> bytes:
        quotation = QuotationService.get_quotation_by_id(db, quotation_id, current_user)
        shipment = quotation.shipment
        customer = quotation.customer

        selected_route = next(
            (r for r in quotation.routes if r.route_id == quotation.selected_route_id),
            None,
        )

        distance_nm = selected_route.distance_nm if selected_route else 0.0
        transit_days = selected_route.transit_days if selected_route else quotation.transit_days
        transshipments = selected_route.transshipments if selected_route else 0
        route_type = selected_route.route_type if selected_route else "Direct"
        selected_score = selected_route.route_score if selected_route else None

        # Lookup verified intermediate stops in active DB dataset (if any exist)
        verified_intermediate: List[str] = []
        active_ds = db.query(RouteDataset).filter(RouteDataset.is_active == True).first()
        if active_ds:
            db_route = (
                db.query(DatasetRoute)
                .filter(
                    DatasetRoute.dataset_id == active_ds.id,
                    DatasetRoute.route_id == quotation.selected_route_id,
                )
                .first()
            )
            if db_route and db_route.stops:
                verified_intermediate = [
                    s.port_name for s in db_route.stops if s.port_role == "TRANSSHIPMENT" and s.is_verified
                ]

        candidate_summary = [
            {
                "route_id": r.route_id,
                "route_type": r.route_type,
                "distance_nm": r.distance_nm,
                "transit_days": r.transit_days,
                "transshipments": r.transshipments,
                "route_score": r.route_score,
                "is_cheapest": r.is_cheapest,
                "is_fastest": r.is_fastest,
                "is_balanced": r.is_balanced,
            }
            for r in sorted(quotation.routes or [], key=lambda x: x.route_score, reverse=True)
        ]

        selling_usd = float(quotation.selling_price_usd) if quotation.selling_price_usd is not None else float(quotation.estimated_total_usd)
        display_curr = quotation.display_currency or quotation.currency or "USD"
        converted_amt = float(quotation.converted_amount) if quotation.converted_amount is not None else selling_usd
        exch_rate = float(quotation.exchange_rate) if quotation.exchange_rate is not None else 1.0

        pdf_bytes = generate_quotation_pdf(
            quotation_number=quotation.quote_number,
            created_at=quotation.created_at,
            customer_name=customer.full_name,
            customer_email=customer.email,
            company_name=customer.company_name or "",
            origin=shipment.origin,
            destination=shipment.destination,
            cargo_type=shipment.cargo_type,
            container_type=shipment.container_type,
            container_quantity=quotation.container_quantity,
            total_weight_kg=shipment.cargo_weight,
            selected_route_id=quotation.selected_route_id,
            distance_nm=distance_nm,
            transit_days=transit_days,
            transshipments=transshipments,
            route_type=route_type,
            base_freight_usd=selling_usd / max(1, quotation.container_quantity),
            estimated_total_usd=selling_usd,
            strategy_used=quotation.strategy_used,
            trade_off_explanation=quotation.trade_off_explanation or "",
            quotation_status=quotation.status,
            display_currency=display_curr,
            converted_amount=converted_amt,
            exchange_rate=exch_rate,
            exchange_rate_source=quotation.exchange_rate_source or "USD Base Currency",
            fx_data_status=getattr(quotation, "fx_data_status", "USD_BASE") or "USD_BASE",
            exchange_rate_timestamp=quotation.exchange_rate_timestamp,
            valid_until=quotation.valid_until,
            weight_validation_status=quotation.weight_validation_status,
            selected_route_score=selected_score,
            verified_intermediate_ports=verified_intermediate,
            candidate_routes_summary=candidate_summary,
        )
        return pdf_bytes

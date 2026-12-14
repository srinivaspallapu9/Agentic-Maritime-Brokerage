import io
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import List, Dict, Any, Tuple, Optional
import pandas as pd
from fastapi import HTTPException, status, UploadFile
from sqlalchemy.orm import Session

from app.models.pricing import PricingRecord, MarginPolicy, PricingSourceType
from app.models.user import User
from app.agents.route_agent.loader import RouteDatasetLoader
from app.agents.pricing_agent.pricing_loader import PricingDatasetLoader
from app.agents.pricing_agent.pricing_validator import validate_pricing_dataframe
from app.agents.pricing_agent.pricing_calculator import calculate_operating_cost
from app.agents.margin_agent.margin_optimizer import optimize_margin
from app.agents.margin_agent.margin_models import MarginPolicyConfig, MarginStatus
from app.schemas.pricing import (
    PricingRecordCreate,
    PricingRecordUpdate,
    PricingRecordAdminResponse,
    PricingDirectoryPageResponse,
    PricingValidationReport,
    MarginPolicyUpdate,
)
from app.services.audit_service import AuditService


class PricingService:
    @staticmethod
    def _ensure_seeded(db: Session, backfill_estimates: bool = True) -> None:
        PricingDatasetLoader.get_instance().load_active_dataset(db=db)
        if backfill_estimates:
            PricingService.backfill_reference_estimates(db=db)

    @staticmethod
    def get_or_create_margin_policy(db: Session) -> MarginPolicy:
        policy = db.query(MarginPolicy).order_by(MarginPolicy.updated_at.desc()).first()
        if not policy:
            policy = MarginPolicy(
                policy_name="DEFAULT_BROKERAGE_POLICY",
                min_margin_percent=Decimal("5.00"),
                max_margin_percent=Decimal("60.00"),
                est_fuel_per_nm=Decimal("0.01150"),
                est_base_port_usd=Decimal("65.00"),
                est_transshipment_port_usd=Decimal("5.00"),
                est_base_risk_usd=Decimal("45.00"),
                est_transshipment_risk_usd=Decimal("5.00"),
                est_default_demand_factor=Decimal("1.0000"),
                est_default_margin_percent=Decimal("15.00"),
                is_active=True,
            )
            db.add(policy)
            db.commit()
            db.refresh(policy)
        return policy

    @staticmethod
    def update_margin_policy(db: Session, data: MarginPolicyUpdate, admin_user: User) -> MarginPolicy:
        if data.max_margin_percent is not None and data.min_margin_percent > data.max_margin_percent:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Minimum permitted margin cannot exceed maximum permitted margin.",
            )
        policy = PricingService.get_or_create_margin_policy(db)
        policy.min_margin_percent = data.min_margin_percent
        policy.max_margin_percent = data.max_margin_percent
        if data.est_fuel_per_nm is not None:
            policy.est_fuel_per_nm = data.est_fuel_per_nm
        if data.est_base_port_usd is not None:
            policy.est_base_port_usd = data.est_base_port_usd
        if data.est_transshipment_port_usd is not None:
            policy.est_transshipment_port_usd = data.est_transshipment_port_usd
        if data.est_base_risk_usd is not None:
            policy.est_base_risk_usd = data.est_base_risk_usd
        if data.est_transshipment_risk_usd is not None:
            policy.est_transshipment_risk_usd = data.est_transshipment_risk_usd
        if data.est_default_demand_factor is not None:
            policy.est_default_demand_factor = data.est_default_demand_factor
        if data.est_default_margin_percent is not None:
            policy.est_default_margin_percent = data.est_default_margin_percent

        policy.updated_by = admin_user.id
        db.commit()
        db.refresh(policy)

        AuditService.log(
            db=db,
            action="UPDATE_MARGIN_POLICY",
            resource_type="MARGIN_POLICY",
            resource_id=policy.id,
            user_id=admin_user.id,
            user_email=admin_user.email,
            details={
                "min_margin_percent": float(policy.min_margin_percent),
                "max_margin_percent": float(policy.max_margin_percent) if policy.max_margin_percent is not None else None,
            },
        )
        return policy

    @staticmethod
    def backfill_reference_estimates(
        db: Session,
        admin_user: Optional[User] = None,
        recalculate_existing_estimates: bool = False,
    ) -> Dict[str, int]:
        """
        Generates clearly labelled REFERENCE_ESTIMATE pricing records for active routes
        without tariff coverage, using the deterministic Admin-configurable estimation policy.
        Preserves all VERIFIED_TARIFF and ADMIN_ENTERED records untouched.
        """
        routes_df = RouteDatasetLoader.get_dataset(db=db)
        if routes_df is None or routes_df.empty:
            return {"inserted": 0, "updated": 0, "requires_review": 0}

        policy = PricingService.get_or_create_margin_policy(db)
        fuel_per_nm = Decimal(str(policy.est_fuel_per_nm or "0.01150"))
        base_port = Decimal(str(policy.est_base_port_usd or "65.00"))
        trans_port = Decimal(str(policy.est_transshipment_port_usd or "5.00"))
        base_risk = Decimal(str(policy.est_base_risk_usd or "45.00"))
        trans_risk = Decimal(str(policy.est_transshipment_risk_usd or "5.00"))
        default_demand = Decimal(str(policy.est_default_demand_factor or "1.0000"))
        default_margin = Decimal(str(policy.est_default_margin_percent or "15.00"))

        existing_records = {
            r.route_id.strip(): r for r in db.query(PricingRecord).all()
        }
        existing_pids = {r.pricing_id.strip() for r in existing_records.values()}

        inserted = 0
        updated = 0
        review_count = 0
        now = datetime.now(timezone.utc)
        new_objects: List[PricingRecord] = []

        for _, row in routes_df.iterrows():
            rid = str(row["route_id"]).strip()
            existing = existing_records.get(rid)

            if existing is not None and not recalculate_existing_estimates:
                continue
            if existing is not None and existing.pricing_source in (
                PricingSourceType.VERIFIED_TARIFF.value,
                PricingSourceType.ADMIN_ENTERED.value,
            ):
                continue

            # Validate sufficiency of route fields before estimating
            try:
                dist = Decimal(str(row["distance_nm"]))
                base_freight = Decimal(str(row["base_freight_usd"]))
                trans = int(row["transshipments"])
                days = Decimal(str(row["transit_days"]))
                sufficient = dist > Decimal("0") and base_freight > Decimal("0") and days > Decimal("0") and trans >= 0
            except Exception:
                sufficient = False
                dist = Decimal("0")
                trans = 0

            if not sufficient:
                review_count += 1
                fuel_est = Decimal("0.00")
                port_est = Decimal("0.00")
                risk_est = Decimal("0.00")
                requires_review = True
                is_active_flag = False
            else:
                raw_fuel = (dist * fuel_per_nm).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                fuel_est = max(Decimal("45.00"), min(Decimal("250.00"), raw_fuel))
                port_est = (base_port + (Decimal(trans) * trans_port)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                risk_est = (base_risk + (Decimal(trans) * trans_risk)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                requires_review = False
                is_active_flag = True

            if existing is None:
                pid = f"EST-{rid}"
                if pid in existing_pids:
                    pid = f"EST-{rid}-{len(existing_pids)}"
                existing_pids.add(pid)
                new_objects.append(
                    PricingRecord(
                        pricing_id=pid,
                        route_id=rid,
                        fuel_surcharge_usd=fuel_est,
                        port_charge_usd=port_est,
                        demand_factor=default_demand,
                        risk_surcharge_usd=risk_est,
                        target_margin_percent=default_margin,
                        is_active=is_active_flag,
                        source="deterministic_estimation_policy",
                        pricing_source=PricingSourceType.REFERENCE_ESTIMATE.value,
                        is_estimated=True,
                        requires_admin_review=requires_review,
                        methodology_version="M2-EST-v1.0",
                        updated_by=admin_user.id if admin_user else None,
                        last_updated_at=now,
                    )
                )
                inserted += 1
            else:
                existing.fuel_surcharge_usd = fuel_est
                existing.port_charge_usd = port_est
                existing.demand_factor = default_demand
                existing.risk_surcharge_usd = risk_est
                existing.target_margin_percent = default_margin
                existing.requires_admin_review = requires_review
                existing.is_active = is_active_flag
                existing.methodology_version = "M2-EST-v1.0"
                existing.last_updated_at = now
                if admin_user:
                    existing.updated_by = admin_user.id
                updated += 1

        if new_objects:
            db.bulk_save_objects(new_objects)
        if new_objects or updated > 0:
            db.commit()
            PricingDatasetLoader.get_instance().refresh(db=db)

        if admin_user and (inserted > 0 or updated > 0):
            AuditService.log(
                db=db,
                action="SYNC_PRICING_COVERAGE",
                resource_type="PRICING_RECORD",
                user_id=admin_user.id,
                user_email=admin_user.email,
                details={"inserted_estimates": inserted, "updated_estimates": updated, "requires_review": review_count},
            )

        return {"inserted": inserted, "updated": updated, "requires_review": review_count}

    @staticmethod
    def _build_admin_responses(
        db: Session,
        records: List[PricingRecord],
    ) -> List[PricingRecordAdminResponse]:
        routes_df = RouteDatasetLoader.get_dataset(db=db)
        policy = PricingService.get_or_create_margin_policy(db)
        policy_cfg = MarginPolicyConfig(
            min_margin_percent=Decimal(str(policy.min_margin_percent)),
            max_margin_percent=Decimal(str(policy.max_margin_percent)) if policy.max_margin_percent is not None else None,
        )

        route_map: Dict[str, Any] = {}
        if routes_df is not None and not routes_df.empty:
            for _, r in routes_df.iterrows():
                route_map[str(r["route_id"]).strip()] = r

        results: List[PricingRecordAdminResponse] = []
        for rec in records:
            route_row = route_map.get(rec.route_id.strip())
            route_exists = route_row is not None
            origin = str(route_row["origin"]) if route_exists else None
            destination = str(route_row["destination"]) if route_exists else None
            base_freight = Decimal(str(route_row["base_freight_usd"])) if route_exists else None

            op_cost_val = None
            sell_val = None
            profit_val = None
            actual_m_val = None

            if base_freight is not None and not rec.requires_admin_review:
                try:
                    calc = calculate_operating_cost(
                        base_freight_usd=base_freight,
                        fuel_surcharge_usd=Decimal(str(rec.fuel_surcharge_usd)),
                        port_charge_usd=Decimal(str(rec.port_charge_usd)),
                        risk_surcharge_usd=Decimal(str(rec.risk_surcharge_usd)),
                        demand_factor=Decimal(str(rec.demand_factor)),
                        container_quantity=1,
                    )
                    op_cost_dec = calc["adjusted_operating_cost_usd"]
                    op_cost_val = float(op_cost_dec)
                    margin_res = optimize_margin(
                        route_id=rec.route_id,
                        operating_cost_usd=op_cost_dec,
                        target_margin_percent=Decimal(str(rec.target_margin_percent)),
                        container_quantity=1,
                        pricing_id=rec.pricing_id,
                        policy=policy_cfg,
                    )
                    if margin_res.margin_status == MarginStatus.SUCCESS:
                        sell_val = float(margin_res.recommended_selling_price_usd)
                        profit_val = float(margin_res.expected_profit_usd)
                        actual_m_val = float(margin_res.actual_margin_percent)
                except Exception:
                    pass

            results.append(
                PricingRecordAdminResponse(
                    id=rec.id,
                    pricing_id=rec.pricing_id,
                    route_id=rec.route_id,
                    origin=origin,
                    destination=destination,
                    base_freight_usd=float(base_freight) if base_freight is not None else None,
                    fuel_surcharge_usd=float(rec.fuel_surcharge_usd),
                    port_charge_usd=float(rec.port_charge_usd),
                    demand_factor=float(rec.demand_factor),
                    risk_surcharge_usd=float(rec.risk_surcharge_usd),
                    target_margin_percent=float(rec.target_margin_percent),
                    modeled_operating_cost_usd=op_cost_val,
                    modeled_selling_price_usd=sell_val,
                    expected_profit_usd=profit_val,
                    actual_margin_percent=actual_m_val,
                    route_exists=route_exists,
                    is_active=rec.is_active,
                    source=rec.source,
                    pricing_source=rec.pricing_source or PricingSourceType.VERIFIED_TARIFF.value,
                    is_estimated=bool(rec.is_estimated),
                    requires_admin_review=bool(rec.requires_admin_review),
                    methodology_version=rec.methodology_version,
                    last_updated_at=rec.last_updated_at or rec.updated_at,
                    updated_at=rec.updated_at,
                )
            )
        return results

    @staticmethod
    def list_pricing_records(db: Session) -> List[PricingRecordAdminResponse]:
        PricingService._ensure_seeded(db)
        records = db.query(PricingRecord).order_by(PricingRecord.is_estimated.asc(), PricingRecord.route_id.asc()).all()
        return PricingService._build_admin_responses(db, records)

    @staticmethod
    def list_pricing_directory(
        db: Session,
        search: Optional[str] = None,
        pricing_source: Optional[str] = None,
        requires_review: Optional[bool] = None,
        page: int = 1,
        page_size: int = 25,
    ) -> PricingDirectoryPageResponse:
        PricingService._ensure_seeded(db)
        all_items = PricingService.list_pricing_records(db)

        filtered = all_items
        if search and search.strip():
            q = search.strip().lower()
            filtered = [
                r for r in filtered
                if q in r.pricing_id.lower()
                or q in r.route_id.lower()
                or (r.origin and q in r.origin.lower())
                or (r.destination and q in r.destination.lower())
            ]
        if pricing_source and pricing_source.strip():
            src = pricing_source.strip().upper()
            filtered = [r for r in filtered if r.pricing_source.upper() == src]
        if requires_review is not None:
            filtered = [r for r in filtered if r.requires_admin_review == requires_review]

        total = len(filtered)
        page_size = max(1, min(100, page_size))
        total_pages = max(1, (total + page_size - 1) // page_size)
        safe_page = max(1, min(page, total_pages))
        start = (safe_page - 1) * page_size
        end = start + page_size

        return PricingDirectoryPageResponse(
            items=filtered[start:end],
            total=total,
            page=safe_page,
            page_size=page_size,
            total_pages=total_pages,
        )

    @staticmethod
    def export_pricing_csv(db: Session) -> str:
        PricingService._ensure_seeded(db)
        records = db.query(PricingRecord).order_by(PricingRecord.route_id.asc()).all()
        rows = [
            {
                "pricing_id": r.pricing_id,
                "route_id": r.route_id,
                "fuel_surcharge_usd": float(r.fuel_surcharge_usd),
                "port_charge_usd": float(r.port_charge_usd),
                "demand_factor": float(r.demand_factor),
                "risk_surcharge_usd": float(r.risk_surcharge_usd),
                "target_margin_percent": float(r.target_margin_percent),
                "pricing_source": r.pricing_source,
                "is_estimated": bool(r.is_estimated),
                "requires_admin_review": bool(r.requires_admin_review),
                "methodology_version": r.methodology_version or "",
                "last_updated_at": (r.last_updated_at or r.updated_at).isoformat(),
            }
            for r in records
        ]
        df = pd.DataFrame(rows)
        return df.to_csv(index=False)

    @staticmethod
    def create_pricing_record(
        db: Session,
        data: PricingRecordCreate,
        admin_user: User,
    ) -> PricingRecordAdminResponse:
        PricingService._ensure_seeded(db)
        pid = data.pricing_id.strip()
        rid = data.route_id.strip()

        routes_df = RouteDatasetLoader.get_dataset(db=db)
        valid_routes = set(routes_df["route_id"].astype(str).str.strip()) if not routes_df.empty else set()
        if rid not in valid_routes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Route ID '{rid}' does not exist in the active routes dataset.",
            )

        if db.query(PricingRecord).filter(PricingRecord.pricing_id == pid).first():
            raise HTTPException(status_code=409, detail=f"Pricing ID '{pid}' already exists.")
        if db.query(PricingRecord).filter(PricingRecord.route_id == rid).first():
            raise HTTPException(status_code=409, detail=f"A pricing record already exists for route '{rid}'.")

        now = datetime.now(timezone.utc)
        record = PricingRecord(
            pricing_id=pid,
            route_id=rid,
            fuel_surcharge_usd=data.fuel_surcharge_usd,
            port_charge_usd=data.port_charge_usd,
            demand_factor=data.demand_factor,
            risk_surcharge_usd=data.risk_surcharge_usd,
            target_margin_percent=data.target_margin_percent,
            is_active=data.is_active,
            source="admin_manual",
            pricing_source=data.pricing_source or PricingSourceType.ADMIN_ENTERED.value,
            is_estimated=bool(data.is_estimated),
            requires_admin_review=False,
            methodology_version="M2-ADMIN-v1",
            updated_by=admin_user.id,
            last_updated_at=now,
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        PricingDatasetLoader.get_instance().refresh(db=db)

        AuditService.log(
            db=db,
            action="CREATE_PRICING_RECORD",
            resource_type="PRICING_RECORD",
            resource_id=record.id,
            user_id=admin_user.id,
            user_email=admin_user.email,
            details={"pricing_id": pid, "route_id": rid},
        )
        return PricingService._build_admin_responses(db, [record])[0]

    @staticmethod
    def update_pricing_record(
        db: Session,
        pricing_id: str,
        data: PricingRecordUpdate,
        admin_user: User,
    ) -> PricingRecordAdminResponse:
        PricingService._ensure_seeded(db)
        record = (
            db.query(PricingRecord)
            .filter((PricingRecord.pricing_id == pricing_id) | (PricingRecord.id == pricing_id))
            .first()
        )
        if not record:
            raise HTTPException(status_code=404, detail=f"Pricing record '{pricing_id}' not found.")

        modified_values = False
        if data.fuel_surcharge_usd is not None:
            record.fuel_surcharge_usd = data.fuel_surcharge_usd
            modified_values = True
        if data.port_charge_usd is not None:
            record.port_charge_usd = data.port_charge_usd
            modified_values = True
        if data.demand_factor is not None:
            record.demand_factor = data.demand_factor
            modified_values = True
        if data.risk_surcharge_usd is not None:
            record.risk_surcharge_usd = data.risk_surcharge_usd
            modified_values = True
        if data.target_margin_percent is not None:
            record.target_margin_percent = data.target_margin_percent
            modified_values = True
        if data.is_active is not None:
            record.is_active = data.is_active
        if data.requires_admin_review is not None:
            record.requires_admin_review = data.requires_admin_review

        if modified_values:
            record.pricing_source = PricingSourceType.ADMIN_ENTERED.value
            record.is_estimated = False
            record.requires_admin_review = False
            record.methodology_version = "M2-ADMIN-v1"
            record.source = "admin_manual"

        record.last_updated_at = datetime.now(timezone.utc)
        record.updated_by = admin_user.id
        db.commit()
        db.refresh(record)
        PricingDatasetLoader.get_instance().refresh(db=db)

        AuditService.log(
            db=db,
            action="UPDATE_PRICING_RECORD",
            resource_type="PRICING_RECORD",
            resource_id=record.id,
            user_id=admin_user.id,
            user_email=admin_user.email,
            details={
                "pricing_id": record.pricing_id,
                "route_id": record.route_id,
                "is_active": record.is_active,
                "pricing_source": record.pricing_source,
                "target_margin_percent": float(record.target_margin_percent),
            },
        )
        return PricingService._build_admin_responses(db, [record])[0]

    @staticmethod
    def upload_pricing_csv(
        db: Session,
        file: UploadFile,
        admin_user: User,
    ) -> Tuple[int, str]:
        if not file.filename or not file.filename.endswith(".csv"):
            raise HTTPException(status_code=400, detail="Only CSV files (.csv) are accepted for pricing datasets.")

        content = file.file.read()
        try:
            df = pd.read_csv(io.BytesIO(content), dtype=str)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Unable to parse CSV file: {exc}")

        routes_df = RouteDatasetLoader.get_dataset(db=db)
        valid_routes = set(routes_df["route_id"].astype(str).str.strip()) if not routes_df.empty else set()

        is_valid, errors, stats = validate_pricing_dataframe(df, valid_route_ids=valid_routes)
        if not is_valid:
            raise HTTPException(
                status_code=422,
                detail=f"Pricing CSV validation failed: {'; '.join(errors[:5])}",
            )

        now = datetime.now(timezone.utc)
        count = 0
        for _, row in df.iterrows():
            pid = str(row["pricing_id"]).strip()
            rid = str(row["route_id"]).strip()

            raw_source = str(row.get("pricing_source", "")).strip().upper()
            raw_est = str(row.get("is_estimated", "")).strip().lower()
            is_est = raw_est in ("true", "1", "yes") or raw_source == PricingSourceType.REFERENCE_ESTIMATE.value
            p_src = (
                raw_source
                if raw_source in (
                    PricingSourceType.VERIFIED_TARIFF.value,
                    PricingSourceType.REFERENCE_ESTIMATE.value,
                    PricingSourceType.ADMIN_ENTERED.value,
                )
                else (PricingSourceType.REFERENCE_ESTIMATE.value if is_est else PricingSourceType.VERIFIED_TARIFF.value)
            )
            meth = str(row.get("methodology_version", "")).strip() or ("M2-EST-v1.0" if is_est else "M2-TARIFF-v1")

            existing = db.query(PricingRecord).filter(
                (PricingRecord.pricing_id == pid) | (PricingRecord.route_id == rid)
            ).first()

            if existing:
                existing.pricing_id = pid
                existing.route_id = rid
                existing.fuel_surcharge_usd = Decimal(str(row["fuel_surcharge_usd"]))
                existing.port_charge_usd = Decimal(str(row["port_charge_usd"]))
                existing.demand_factor = Decimal(str(row["demand_factor"]))
                existing.risk_surcharge_usd = Decimal(str(row["risk_surcharge_usd"]))
                existing.target_margin_percent = Decimal(str(row["target_margin_percent"]))
                existing.is_active = True
                existing.source = file.filename
                existing.pricing_source = p_src
                existing.is_estimated = is_est
                existing.requires_admin_review = False
                existing.methodology_version = meth
                existing.last_updated_at = now
                existing.updated_by = admin_user.id
            else:
                db.add(
                    PricingRecord(
                        pricing_id=pid,
                        route_id=rid,
                        fuel_surcharge_usd=Decimal(str(row["fuel_surcharge_usd"])),
                        port_charge_usd=Decimal(str(row["port_charge_usd"])),
                        demand_factor=Decimal(str(row["demand_factor"])),
                        risk_surcharge_usd=Decimal(str(row["risk_surcharge_usd"])),
                        target_margin_percent=Decimal(str(row["target_margin_percent"])),
                        is_active=True,
                        source=file.filename,
                        pricing_source=p_src,
                        is_estimated=is_est,
                        requires_admin_review=False,
                        methodology_version=meth,
                        last_updated_at=now,
                        updated_by=admin_user.id,
                    )
                )
            count += 1

        db.commit()
        PricingDatasetLoader.get_instance().refresh(db=db)

        AuditService.log(
            db=db,
            action="UPLOAD_PRICING_DATASET",
            resource_type="PRICING_RECORD",
            user_id=admin_user.id,
            user_email=admin_user.email,
            details={"filename": file.filename, "records_processed": count},
        )
        return count, f"Successfully validated and imported {count} pricing record(s) from {file.filename}."

    @staticmethod
    def validate_against_routes(db: Session) -> PricingValidationReport:
        PricingService._ensure_seeded(db)
        routes_df = RouteDatasetLoader.get_dataset(db=db)
        records = db.query(PricingRecord).all()
        policy = PricingService.get_or_create_margin_policy(db)

        route_ids = set(routes_df["route_id"].astype(str).str.strip()) if not routes_df.empty else set()
        active_pricing_by_route = {r.route_id.strip(): r for r in records if r.is_active}

        missing_routes = sorted(route_ids - set(active_pricing_by_route.keys()))
        orphaned_pricing = [r.pricing_id for r in records if r.route_id.strip() not in route_ids]

        verified_count = sum(1 for r in active_pricing_by_route.values() if r.pricing_source == PricingSourceType.VERIFIED_TARIFF.value and not r.is_estimated)
        estimated_count = sum(1 for r in active_pricing_by_route.values() if r.is_estimated or r.pricing_source == PricingSourceType.REFERENCE_ESTIMATE.value)
        admin_entered_count = sum(1 for r in active_pricing_by_route.values() if r.pricing_source == PricingSourceType.ADMIN_ENTERED.value)
        review_count = sum(1 for r in records if r.requires_admin_review)

        missing_sample = []
        if not routes_df.empty and missing_routes:
            sample_ids = set(missing_routes[:15])
            sub = routes_df[routes_df["route_id"].astype(str).str.strip().isin(sample_ids)]
            for _, row in sub.iterrows():
                missing_sample.append({
                    "route_id": str(row["route_id"]),
                    "origin": str(row["origin"]),
                    "destination": str(row["destination"]),
                    "base_freight_usd": float(row["base_freight_usd"]),
                })

        policy_violations = []
        min_m = Decimal(str(policy.min_margin_percent))
        max_m = Decimal(str(policy.max_margin_percent)) if policy.max_margin_percent is not None else None
        for r in records:
            if not r.is_active or r.requires_admin_review:
                continue
            m = Decimal(str(r.target_margin_percent))
            if m < min_m:
                policy_violations.append({
                    "pricing_id": r.pricing_id,
                    "route_id": r.route_id,
                    "reason": f"Target margin {m}% is below policy minimum {min_m}%",
                })
            elif max_m is not None and m > max_m:
                policy_violations.append({
                    "pricing_id": r.pricing_id,
                    "route_id": r.route_id,
                    "reason": f"Target margin {m}% exceeds policy maximum {max_m}%",
                })

        valid_matched = len(route_ids & set(active_pricing_by_route.keys()))
        coverage_pct = round((valid_matched / len(route_ids)) * 100.0, 2) if route_ids else 0.0

        return PricingValidationReport(
            total_active_routes=len(route_ids),
            total_pricing_records=len(records),
            active_pricing_records=len(active_pricing_by_route),
            valid_matched_routes=valid_matched,
            verified_pricing_records=verified_count,
            estimated_pricing_records=estimated_count,
            admin_entered_records=admin_entered_count,
            records_requiring_review=review_count,
            coverage_percent=coverage_pct,
            routes_missing_pricing=missing_routes[:50],
            routes_missing_pricing_sample=missing_sample,
            orphaned_pricing_records=orphaned_pricing,
            policy_violations=policy_violations,
            is_healthy=(
                len(missing_routes) == 0
                and len(orphaned_pricing) == 0
                and len(policy_violations) == 0
                and review_count == 0
            ),
        )

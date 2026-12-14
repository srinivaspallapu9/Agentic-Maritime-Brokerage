import io
import pandas as pd
from typing import List, Tuple
from sqlalchemy.orm import Session
from fastapi import HTTPException, status, UploadFile
from app.models.dataset import RouteDataset, DatasetRoute, DatasetStatus
from app.models.user import User
from app.agents.route_agent.validator import validate_route_dataframe
from app.agents.route_agent.loader import RouteDatasetLoader
from app.services.audit_service import AuditService


class DatasetService:
    @staticmethod
    def upload_dataset(
        db: Session,
        file: UploadFile,
        admin_user: User,
    ) -> Tuple[RouteDataset, int]:
        if not file.filename.endswith(".csv"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only CSV files (.csv) are accepted for route datasets.",
            )

        content = file.file.read()
        try:
            df = pd.read_csv(io.BytesIO(content))
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unable to parse CSV file: {str(e)}",
            )

        # Validate with route validator
        is_valid, errors, stats = validate_route_dataframe(df)
        if not is_valid:
            error_preview = "; ".join(errors[:5])
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Dataset validation failed: {error_preview}",
            )

        # Determine next version
        datasets = db.query(RouteDataset).all()
        new_version_num = len(datasets) + 1
        new_version_str = f"v{new_version_num}"

        # Deactivate previous active datasets
        db.query(RouteDataset).filter(RouteDataset.is_active == True).update({
            "is_active": False,
            "status": DatasetStatus.SUPERSEDED.value,
        })

        new_dataset = RouteDataset(
            filename=file.filename,
            version=new_version_str,
            total_records=len(df),
            valid_records=len(df),
            invalid_records=0,
            is_active=True,
            status=DatasetStatus.ACTIVE.value,
            uploaded_by=admin_user.id,
        )
        db.add(new_dataset)
        db.flush()

        # Insert dataset route rows
        routes_to_insert = []
        for _, row in df.iterrows():
            r = DatasetRoute(
                dataset_id=new_dataset.id,
                route_id=str(row["route_id"]).strip(),
                origin=str(row["origin"]).strip(),
                destination=str(row["destination"]).strip(),
                distance_nm=float(row["distance_nm"]),
                transit_days=float(row["transit_days"]),
                transshipments=int(row["transshipments"]),
                route_type=str(row["route_type"]).strip(),
                base_freight_usd=float(row["base_freight_usd"]),
            )
            routes_to_insert.append(r)
        
        db.bulk_save_objects(routes_to_insert)
        db.commit()
        db.refresh(new_dataset)

        # Update in-memory loader cache immediately
        RouteDatasetLoader.update_dataset(df, version=new_version_str, dataset_id=new_dataset.id)

        AuditService.log(
            db=db,
            action="UPLOAD_ROUTE_DATASET",
            resource_type="ROUTE_DATASET",
            resource_id=new_dataset.id,
            user_id=admin_user.id,
            user_email=admin_user.email,
            details={
                "filename": file.filename,
                "version": new_version_str,
                "record_count": len(df),
            },
        )
        return new_dataset, len(df)

    @staticmethod
    def list_datasets(db: Session) -> List[RouteDataset]:
        return db.query(RouteDataset).order_by(RouteDataset.uploaded_at.desc()).all()

    @staticmethod
    def activate_dataset(db: Session, dataset_id: str, admin_user: User) -> RouteDataset:
        target = db.query(RouteDataset).filter(RouteDataset.id == dataset_id).first()
        if not target:
            raise HTTPException(status_code=404, detail="Dataset not found.")

        # Deactivate others
        db.query(RouteDataset).filter(RouteDataset.is_active == True).update({
            "is_active": False,
            "status": DatasetStatus.SUPERSEDED.value,
        })
        target.is_active = True
        target.status = DatasetStatus.ACTIVE.value
        db.commit()
        db.refresh(target)

        # Reconstruct DataFrame from DB rows to update memory loader
        routes = db.query(DatasetRoute).filter(DatasetRoute.dataset_id == target.id).all()
        data = [
            {
                "route_id": r.route_id,
                "origin": r.origin,
                "destination": r.destination,
                "distance_nm": r.distance_nm,
                "transit_days": r.transit_days,
                "transshipments": r.transshipments,
                "route_type": r.route_type,
                "base_freight_usd": r.base_freight_usd,
            }
            for r in routes
        ]
        df = pd.DataFrame(data)
        RouteDatasetLoader.update_dataset(df, version=target.version, dataset_id=target.id)

        AuditService.log(
            db=db,
            action="ACTIVATE_ROUTE_DATASET",
            resource_type="ROUTE_DATASET",
            resource_id=target.id,
            user_id=admin_user.id,
            user_email=admin_user.email,
            details={"version": target.version},
        )
        return target

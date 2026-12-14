import os
import threading
from decimal import Decimal
from typing import Optional, Dict, Any, List, Tuple, Set
import pandas as pd
from sqlalchemy.orm import Session
from app.core.config import settings
from app.agents.pricing_agent.pricing_validator import (
    validate_pricing_dataframe,
    PricingDatasetValidationError,
    REQUIRED_PRICING_COLUMNS,
)


class PricingDatasetLoader:
    _instance: Optional["PricingDatasetLoader"] = None
    _lock = threading.Lock()

    def __init__(self, csv_path: Optional[str] = None):
        self.csv_path = csv_path or settings.PRICING_DATASET_PATH
        self._df: Optional[pd.DataFrame] = None
        self._load_lock = threading.Lock()

    @classmethod
    def get_instance(cls, csv_path: Optional[str] = None) -> "PricingDatasetLoader":
        with cls._lock:
            if cls._instance is None:
                cls._instance = cls(csv_path)
            return cls._instance

    @classmethod
    def load_initial_dataset(cls, db: Optional[Session] = None, valid_route_ids: Optional[Set[str]] = None) -> pd.DataFrame:
        return cls.get_instance().load_active_dataset(db=db, valid_route_ids=valid_route_ids)

    @classmethod
    def get_dataset(cls, db: Optional[Session] = None) -> pd.DataFrame:
        return cls.get_instance().get_dataframe(db=db)

    @classmethod
    def update_dataset(
        cls,
        new_df: pd.DataFrame,
        valid_route_ids: Optional[Set[str]] = None,
    ) -> Tuple[bool, List[str], Dict[str, Any]]:
        return cls.get_instance().set_dataframe(new_df, valid_route_ids=valid_route_ids)

    def load_active_dataset(
        self,
        db: Optional[Session] = None,
        valid_route_ids: Optional[Set[str]] = None,
        force_reload: bool = False,
    ) -> pd.DataFrame:
        """
        Loads active pricing records from PostgreSQL when available (seeding from pricing.csv if empty),
        or loads directly from pricing.csv when running offline/standalone.
        """
        with self._load_lock:
            if self._df is not None and not force_reload and db is None:
                return self._df.copy()

            loaded_from_db = False
            session_created = False
            active_session = db

            try:
                if active_session is None:
                    from app.database.session import SessionLocal, check_db_connection
                    is_connected, _ = check_db_connection()
                    if is_connected:
                        active_session = SessionLocal()
                        session_created = True

                if active_session is not None:
                    from app.models.pricing import PricingRecord
                    total_count = active_session.query(PricingRecord).count()

                    # Bootstrap pricing_records table from pricing.csv on first boot if empty
                    if total_count == 0 and os.path.exists(self.csv_path):
                        csv_df = self._read_csv_raw()
                        is_valid, errors, _ = validate_pricing_dataframe(csv_df, valid_route_ids=valid_route_ids)
                        if is_valid:
                            records = [
                                PricingRecord(
                                    pricing_id=str(row["pricing_id"]).strip(),
                                    route_id=str(row["route_id"]).strip(),
                                    fuel_surcharge_usd=float(Decimal(str(row["fuel_surcharge_usd"]))),
                                    port_charge_usd=float(Decimal(str(row["port_charge_usd"]))),
                                    demand_factor=float(Decimal(str(row["demand_factor"]))),
                                    risk_surcharge_usd=float(Decimal(str(row["risk_surcharge_usd"]))),
                                    target_margin_percent=float(Decimal(str(row["target_margin_percent"]))),
                                    is_active=True,
                                    source="pricing.csv",
                                )
                                for _, row in csv_df.iterrows()
                            ]
                            active_session.bulk_save_objects(records)
                            active_session.commit()
                            total_count = len(records)

                    if total_count > 0:
                        active_rows = (
                            active_session.query(PricingRecord)
                            .filter(PricingRecord.is_active == True)
                            .all()
                        )
                        data = [
                            {
                                "pricing_id": str(r.pricing_id).strip(),
                                "route_id": str(r.route_id).strip(),
                                "fuel_surcharge_usd": str(r.fuel_surcharge_usd),
                                "port_charge_usd": str(r.port_charge_usd),
                                "demand_factor": str(r.demand_factor),
                                "risk_surcharge_usd": str(r.risk_surcharge_usd),
                                "target_margin_percent": str(r.target_margin_percent),
                                "is_active": bool(r.is_active),
                                "pricing_source": str(getattr(r, "pricing_source", "VERIFIED_TARIFF") or "VERIFIED_TARIFF"),
                                "is_estimated": bool(getattr(r, "is_estimated", False)),
                                "requires_admin_review": bool(getattr(r, "requires_admin_review", False)),
                                "methodology_version": str(getattr(r, "methodology_version", "M2-TARIFF-v1") or "M2-TARIFF-v1"),
                            }
                            for r in active_rows
                        ]
                        df = pd.DataFrame(
                            data,
                            columns=REQUIRED_PRICING_COLUMNS
                            + ["is_active", "pricing_source", "is_estimated", "requires_admin_review", "methodology_version"],
                        )
                        self._df = df
                        loaded_from_db = True
            except Exception as exc:
                print(f"Notice: Could not load pricing dataset from PostgreSQL: {exc}")
            finally:
                if session_created and active_session is not None:
                    active_session.close()

            if loaded_from_db and self._df is not None:
                return self._df.copy()

            return self._load_csv_fallback()

    def _read_csv_raw(self) -> pd.DataFrame:
        if not os.path.exists(self.csv_path):
            raise FileNotFoundError(f"Pricing dataset file not found at: {self.csv_path}")
        return pd.read_csv(
            self.csv_path,
            dtype={
                "pricing_id": str,
                "route_id": str,
                "fuel_surcharge_usd": str,
                "port_charge_usd": str,
                "demand_factor": str,
                "risk_surcharge_usd": str,
                "target_margin_percent": str,
            },
        )

    def _load_csv_fallback(self) -> pd.DataFrame:
        try:
            raw_df = self._read_csv_raw()
        except FileNotFoundError:
            raise
        except Exception as exc:
            raise PricingDatasetValidationError(f"Failed to read pricing CSV file: {str(exc)}")

        is_valid, errors, _ = validate_pricing_dataframe(raw_df)
        if not is_valid:
            raise PricingDatasetValidationError("Pricing dataset validation failed", errors=errors)

        raw_df = raw_df.copy()
        raw_df["is_active"] = True
        self._df = raw_df
        return self._df.copy()

    def refresh(self, db: Optional[Session] = None) -> pd.DataFrame:
        return self.load_active_dataset(db=db, force_reload=True)

    def get_dataframe(self, db: Optional[Session] = None) -> pd.DataFrame:
        if db is not None or self._df is None:
            return self.load_active_dataset(db=db, force_reload=(db is not None))
        return self._df.copy()

    def set_dataframe(
        self,
        new_df: pd.DataFrame,
        valid_route_ids: Optional[Set[str]] = None,
    ) -> Tuple[bool, List[str], Dict[str, Any]]:
        if new_df is None or new_df.empty:
            with self._load_lock:
                self._df = pd.DataFrame(columns=REQUIRED_PRICING_COLUMNS + ["is_active"])
            return True, [], {"total_records": 0, "valid_records": 0, "invalid_records": 0}

        is_valid, errors, stats = validate_pricing_dataframe(new_df, valid_route_ids=valid_route_ids)
        if not is_valid:
            return False, errors, stats

        with self._load_lock:
            df_copy = new_df.copy()
            if "is_active" not in df_copy.columns:
                df_copy["is_active"] = True
            self._df = df_copy

        return True, [], stats

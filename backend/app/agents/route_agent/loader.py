import os
import threading
import pandas as pd
from typing import Optional, Dict, Any, List, Tuple
from sqlalchemy.orm import Session, joinedload
from app.core.config import settings
from app.agents.route_agent.validator import validate_route_dataframe, DatasetValidationError


class RouteDatasetLoader:
    _instance: Optional["RouteDatasetLoader"] = None
    _lock = threading.Lock()

    def __init__(self, csv_path: Optional[str] = None):
        self.csv_path = csv_path or settings.DATASET_PATH
        self._df: Optional[pd.DataFrame] = None
        self._stops_by_route_id: Dict[str, List[Dict[str, Any]]] = {}
        self._version: str = "v1.0"
        self._dataset_id: Optional[str] = None
        self._load_lock = threading.Lock()

    @classmethod
    def get_instance(cls, csv_path: Optional[str] = None) -> "RouteDatasetLoader":
        with cls._lock:
            if cls._instance is None:
                cls._instance = cls(csv_path)
            return cls._instance

    @classmethod
    def load_initial_dataset(cls, db: Optional[Session] = None) -> pd.DataFrame:
        return cls.get_instance().load_active_dataset(db=db)

    @classmethod
    def get_dataset(cls, db: Optional[Session] = None) -> pd.DataFrame:
        return cls.get_instance().get_dataframe(db=db)

    @classmethod
    def update_dataset(
        cls,
        new_df: pd.DataFrame,
        version: str = "v1.0",
        dataset_id: Optional[str] = None,
    ) -> Tuple[bool, List[str], Dict[str, Any]]:
        return cls.get_instance().set_dataframe(new_df, version, dataset_id=dataset_id)

    def load_active_dataset(self, db: Optional[Session] = None, force_reload: bool = False) -> pd.DataFrame:
        """
        Loads the currently ACTIVE route dataset from PostgreSQL.
        Always checks whether the active DB dataset ID changed to prevent stale cache reads
        after uploads or activations. Falls back to local CSV if DB is unavailable.
        """
        with self._load_lock:
            loaded_from_db = False
            session_created = False
            active_session = db

            try:
                if active_session is None:
                    if self._df is not None and not force_reload:
                        return self._df.copy()
                    from app.database.session import SessionLocal, check_db_connection
                    is_connected, _ = check_db_connection()
                    if is_connected:
                        active_session = SessionLocal()
                        session_created = True

                if active_session is not None:
                    from app.models.dataset import RouteDataset, DatasetRoute
                    active_ds = (
                        active_session.query(RouteDataset)
                        .filter(RouteDataset.is_active == True)
                        .order_by(RouteDataset.uploaded_at.desc())
                        .first()
                    )

                    if active_ds is not None:
                        # Return cache only if active dataset_id & version still match and not force_reload
                        if (
                            not force_reload
                            and self._df is not None
                            and self._dataset_id == active_ds.id
                            and self._version == active_ds.version
                        ):
                            return self._df.copy()

                        routes = (
                            active_session.query(DatasetRoute)
                            .options(joinedload(DatasetRoute.stops))
                            .filter(DatasetRoute.dataset_id == active_ds.id)
                            .all()
                        )
                        if routes:
                            data = []
                            stops_map: Dict[str, List[Dict[str, Any]]] = {}
                            for r in routes:
                                rid = str(r.route_id).strip()
                                data.append({
                                    "route_id": rid,
                                    "origin": str(r.origin).strip(),
                                    "destination": str(r.destination).strip(),
                                    "distance_nm": float(r.distance_nm),
                                    "transit_days": float(r.transit_days),
                                    "transshipments": int(r.transshipments),
                                    "route_type": str(r.route_type).strip(),
                                    "base_freight_usd": float(r.base_freight_usd),
                                })
                                if r.stops:
                                    stops_map[rid] = [
                                        {
                                            "sequence_order": s.sequence_order,
                                            "port_name": s.port_name,
                                            "port_role": s.port_role,
                                            "latitude": s.latitude,
                                            "longitude": s.longitude,
                                            "is_verified": bool(s.is_verified),
                                            "source": s.source,
                                        }
                                        for s in sorted(r.stops, key=lambda x: x.sequence_order)
                                    ]

                            df = pd.DataFrame(data)
                            is_valid, errors, stats = validate_route_dataframe(df)
                            if is_valid:
                                self._df = df
                                self._stops_by_route_id = stops_map
                                self._version = active_ds.version
                                self._dataset_id = active_ds.id
                                loaded_from_db = True
            except Exception as exc:
                print(f"Notice: Could not load active dataset from PostgreSQL: {exc}")
            finally:
                if session_created and active_session is not None:
                    active_session.close()

            if loaded_from_db and self._df is not None:
                return self._df.copy()

            if self._df is not None and not force_reload:
                return self._df.copy()

            return self._load_csv_fallback(force_reload=force_reload)

    def _load_csv_fallback(self, force_reload: bool = False) -> pd.DataFrame:
        if not os.path.exists(self.csv_path):
            raise FileNotFoundError(f"Route dataset file not found at: {self.csv_path}")

        try:
            raw_df = pd.read_csv(
                self.csv_path,
                dtype={"route_id": str, "origin": str, "destination": str, "route_type": str},
            )
        except Exception as e:
            raise DatasetValidationError(f"Failed to read CSV file: {str(e)}")

        is_valid, errors, stats = validate_route_dataframe(raw_df)
        if not is_valid:
            raise DatasetValidationError("Route dataset validation failed", errors=errors)

        self._df = raw_df
        self._stops_by_route_id = {}
        self._version = "v1.0 (local CSV)"
        self._dataset_id = None
        return self._df.copy()

    def load(self, force_reload: bool = False) -> pd.DataFrame:
        return self.load_active_dataset(force_reload=force_reload)

    def refresh(self, db: Optional[Session] = None) -> pd.DataFrame:
        return self.load_active_dataset(db=db, force_reload=True)

    def get_dataframe(self, db: Optional[Session] = None) -> pd.DataFrame:
        if self._df is None or db is not None:
            return self.load_active_dataset(db=db)
        return self._df.copy()

    def get_stops_for_route(self, route_id: str) -> List[Dict[str, Any]]:
        return list(self._stops_by_route_id.get(route_id.strip(), []))

    def get_version(self) -> str:
        return self._version

    def get_dataset_id(self) -> Optional[str]:
        return self._dataset_id

    def set_dataframe(
        self,
        new_df: pd.DataFrame,
        version: str = "v1.0",
        dataset_id: Optional[str] = None,
    ) -> Tuple[bool, List[str], Dict[str, Any]]:
        is_valid, errors, stats = validate_route_dataframe(new_df)
        if not is_valid:
            return False, errors, stats

        with self._load_lock:
            self._df = new_df.copy()
            self._stops_by_route_id = {}
            self._version = version
            self._dataset_id = dataset_id

        return True, [], stats

    def get_summary(self) -> Dict[str, Any]:
        df = self.get_dataframe()
        if df.empty:
            return {
                "total_routes": 0,
                "unique_lanes": 0,
                "origins": [],
                "destinations": [],
                "min_freight_usd": 0.0,
                "max_freight_usd": 0.0,
                "min_transit_days": 0.0,
                "max_transit_days": 0.0,
                "version": self._version,
                "dataset_id": self._dataset_id,
            }

        origins = sorted(df["origin"].astype(str).str.strip().unique().tolist())
        destinations = sorted(df["destination"].astype(str).str.strip().unique().tolist())
        lanes = df[["origin", "destination"]].drop_duplicates().apply(
            lambda r: f"{r['origin']} -> {r['destination']}", axis=1
        ).tolist()

        return {
            "total_routes": int(len(df)),
            "unique_lanes": int(len(lanes)),
            "lanes_list": lanes,
            "origins": origins,
            "destinations": destinations,
            "min_freight_usd": float(df["base_freight_usd"].min()),
            "max_freight_usd": float(df["base_freight_usd"].max()),
            "min_transit_days": float(df["transit_days"].min()),
            "max_transit_days": float(df["transit_days"].max()),
            "version": self._version,
            "dataset_id": self._dataset_id,
        }

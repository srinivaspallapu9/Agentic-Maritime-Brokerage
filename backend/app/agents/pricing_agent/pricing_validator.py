from decimal import Decimal, InvalidOperation
from typing import Dict, Any, List, Optional, Set, Tuple
import pandas as pd

REQUIRED_PRICING_COLUMNS = [
    "pricing_id",
    "route_id",
    "fuel_surcharge_usd",
    "port_charge_usd",
    "demand_factor",
    "risk_surcharge_usd",
    "target_margin_percent",
]


class PricingDatasetValidationError(Exception):
    def __init__(self, message: str, errors: Optional[List[str]] = None):
        super().__init__(message)
        self.message = message
        self.errors = errors or []


def validate_pricing_dataframe(
    df: pd.DataFrame,
    valid_route_ids: Optional[Set[str]] = None,
) -> Tuple[bool, List[str], Dict[str, Any]]:
    """
    Validates a pricing dataset DataFrame against business and relational rules.
    Returns (is_valid, error_list, summary_stats).
    """
    errors: List[str] = []
    missing_route_refs: List[str] = []

    if df is None or df.empty:
        return False, ["Pricing dataset is empty."], {
            "total_records": 0,
            "valid_records": 0,
            "invalid_records": 0,
            "missing_route_references": [],
        }

    missing_cols = [col for col in REQUIRED_PRICING_COLUMNS if col not in df.columns]
    if missing_cols:
        errors.append(f"Missing required pricing columns: {', '.join(missing_cols)}")
        return False, errors, {
            "total_records": len(df),
            "valid_records": 0,
            "invalid_records": len(df),
            "missing_route_references": [],
        }

    null_counts = df[REQUIRED_PRICING_COLUMNS].isnull().sum()
    cols_with_nulls = null_counts[null_counts > 0]
    if not cols_with_nulls.empty:
        for col, count in cols_with_nulls.items():
            errors.append(f"Column '{col}' contains {count} empty or null values.")

    seen_pricing_ids: Set[str] = set()
    seen_route_ids: Set[str] = set()
    valid_mask = pd.Series(True, index=df.index)

    for idx, row in df.iterrows():
        row_num = int(idx) + 1 if isinstance(idx, int) else 1
        pid = str(row.get("pricing_id", "")).strip()
        rid = str(row.get("route_id", "")).strip()

        if not pid or pid.lower() == "nan":
            valid_mask.loc[idx] = False
            errors.append(f"Row {row_num}: pricing_id cannot be blank.")
        elif pid in seen_pricing_ids:
            valid_mask.loc[idx] = False
            errors.append(f"Row {row_num}: Duplicate pricing_id '{pid}'.")
        else:
            seen_pricing_ids.add(pid)

        if not rid or rid.lower() == "nan":
            valid_mask.loc[idx] = False
            errors.append(f"Row {row_num} ({pid}): route_id cannot be blank.")
        elif rid in seen_route_ids:
            valid_mask.loc[idx] = False
            errors.append(f"Row {row_num} ({pid}): Duplicate pricing record for route_id '{rid}'.")
        else:
            seen_route_ids.add(rid)
            if valid_route_ids is not None and rid not in valid_route_ids:
                valid_mask.loc[idx] = False
                missing_route_refs.append(rid)
                errors.append(f"Row {row_num} ({pid}): route_id '{rid}' does not reference an existing active route.")

        for money_col in ("fuel_surcharge_usd", "port_charge_usd", "risk_surcharge_usd"):
            try:
                val = Decimal(str(row.get(money_col)))
                if val.is_nan() or val < Decimal("0"):
                    valid_mask.loc[idx] = False
                    errors.append(f"Row {row_num} ({pid}): {money_col} must be >= 0, got {row.get(money_col)}.")
            except (InvalidOperation, ValueError, TypeError):
                valid_mask.loc[idx] = False
                errors.append(f"Row {row_num} ({pid}): {money_col} is not a valid decimal number.")

        try:
            dfactor = Decimal(str(row.get("demand_factor")))
            if dfactor.is_nan() or dfactor <= Decimal("0"):
                valid_mask.loc[idx] = False
                errors.append(f"Row {row_num} ({pid}): demand_factor must be > 0, got {row.get('demand_factor')}.")
        except (InvalidOperation, ValueError, TypeError):
            valid_mask.loc[idx] = False
            errors.append(f"Row {row_num} ({pid}): demand_factor is not a valid decimal number.")

        try:
            margin_pct = Decimal(str(row.get("target_margin_percent")))
            if margin_pct.is_nan() or margin_pct < Decimal("0") or margin_pct >= Decimal("100"):
                valid_mask.loc[idx] = False
                errors.append(
                    f"Row {row_num} ({pid}): target_margin_percent must be >= 0 and < 100, got {row.get('target_margin_percent')}."
                )
        except (InvalidOperation, ValueError, TypeError):
            valid_mask.loc[idx] = False
            errors.append(f"Row {row_num} ({pid}): target_margin_percent is not a valid decimal number.")

    total_records = len(df)
    valid_records = int(valid_mask.sum())
    invalid_records = total_records - valid_records

    stats = {
        "total_records": total_records,
        "valid_records": valid_records,
        "invalid_records": invalid_records,
        "missing_route_references": sorted(set(missing_route_refs)),
        "error_count": len(errors),
    }

    is_valid = len(errors) == 0 and invalid_records == 0
    return is_valid, errors, stats


def validate_shipment_weight(
    cargo_weight_kg: float,
    container_quantity: int = 1,
    container_type: Optional[str] = None,
    verified_max_weight_per_container_kg: Optional[float] = None,
) -> Tuple[bool, str, str]:
    """
    Validates shipment cargo weight without fabricating capacity rules or overweight charges.
    Enforces verified container weight limits if explicitly configured.
    """
    if cargo_weight_kg is None or cargo_weight_kg <= 0:
        return (
            False,
            "WEIGHT_INVALID_NON_POSITIVE",
            "Cargo weight must be greater than 0 kg.",
        )

    if verified_max_weight_per_container_kg is not None:
        if verified_max_weight_per_container_kg <= 0:
            return (
                False,
                "WEIGHT_CAPACITY_CONFIG_INVALID",
                "Configured container weight limit must be greater than 0 kg.",
            )
        max_total_kg = verified_max_weight_per_container_kg * max(1, container_quantity)
        if cargo_weight_kg > max_total_kg:
            return (
                False,
                "WEIGHT_CAPACITY_EXCEEDED",
                (
                    f"Cargo weight {cargo_weight_kg:,.1f} kg exceeds verified capacity limit of "
                    f"{max_total_kg:,.1f} kg ({verified_max_weight_per_container_kg:,.1f} kg x "
                    f"{container_quantity} {container_type or 'container(s)'})."
                ),
            )
        return (
            True,
            "WEIGHT_VALIDATED_WITHIN_VERIFIED_LIMIT",
            (
                f"Cargo weight {cargo_weight_kg:,.1f} kg verified within configured limit "
                f"({max_total_kg:,.1f} kg); weight-based surcharge is not configured."
            ),
        )

    return (
        True,
        "WEIGHT_RECORDED_NO_WEIGHT_PRICING",
        (
            f"Cargo weight {cargo_weight_kg:,.1f} kg recorded for shipment metadata; "
            "weight-based pricing and capacity limits are not configured, so base freight is preserved without double-counting."
        ),
    )

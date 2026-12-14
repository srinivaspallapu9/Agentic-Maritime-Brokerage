import pandas as pd
from typing import List, Tuple, Dict, Any

REQUIRED_COLUMNS = [
    "route_id",
    "origin",
    "destination",
    "distance_nm",
    "transit_days",
    "transshipments",
    "route_type",
    "base_freight_usd"
]

class DatasetValidationError(Exception):
    def __init__(self, message: str, errors: List[str] = None):
        super().__init__(message)
        self.message = message
        self.errors = errors or []

def validate_route_dataframe(df: pd.DataFrame) -> Tuple[bool, List[str], Dict[str, Any]]:
    """
    Validates a pandas DataFrame according to FreightQuote route specifications.
    Returns (is_valid, error_list, summary_stats).
    """
    errors: List[str] = []
    
    # 1. Required Columns Check
    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        errors.append(f"Missing required columns: {', '.join(missing_cols)}")
        return False, errors, {"total": len(df), "valid": 0, "invalid": len(df)}

    # 2. Empty / Missing Values Check
    null_counts = df[REQUIRED_COLUMNS].isnull().sum()
    cols_with_nulls = null_counts[null_counts > 0]
    if not cols_with_nulls.empty:
        for col, count in cols_with_nulls.items():
            errors.append(f"Column '{col}' contains {count} empty or null values.")

    # 3. Duplicate Route ID Check
    duplicate_ids = df[df.duplicated(subset=["route_id"], keep=False)]["route_id"].unique()
    if len(duplicate_ids) > 0:
        sample_dups = list(duplicate_ids[:5])
        errors.append(f"Duplicate route_id found ({len(duplicate_ids)} duplicates). Examples: {sample_dups}")

    valid_mask = pd.Series(True, index=df.index)

    # 4. Origin & Destination Strings Validation
    for idx, row in df.iterrows():
        origin = str(row.get("origin", "")).strip()
        dest = str(row.get("destination", "")).strip()
        if not origin or not dest:
            valid_mask.loc[idx] = False
            errors.append(f"Row {idx+1}: Origin or Destination is blank.")
        elif origin.lower() == dest.lower():
            valid_mask.loc[idx] = False
            errors.append(f"Row {idx+1}: Origin and Destination cannot be identical ('{origin}').")

        # 5. Numerical Domains Validation
        try:
            dist = float(row.get("distance_nm", 0))
            if dist <= 0:
                valid_mask.loc[idx] = False
                errors.append(f"Row {idx+1} ({row.get('route_id')}): distance_nm must be positive (> 0), got {dist}.")
        except (ValueError, TypeError):
            valid_mask.loc[idx] = False
            errors.append(f"Row {idx+1}: distance_nm is not a valid number.")

        try:
            days = float(row.get("transit_days", 0))
            if days <= 0:
                valid_mask.loc[idx] = False
                errors.append(f"Row {idx+1} ({row.get('route_id')}): transit_days must be positive (> 0), got {days}.")
        except (ValueError, TypeError):
            valid_mask.loc[idx] = False
            errors.append(f"Row {idx+1}: transit_days is not a valid number.")

        try:
            freight = float(row.get("base_freight_usd", 0))
            if freight < 0:
                valid_mask.loc[idx] = False
                errors.append(f"Row {idx+1} ({row.get('route_id')}): base_freight_usd must be non-negative (>= 0), got {freight}.")
        except (ValueError, TypeError):
            valid_mask.loc[idx] = False
            errors.append(f"Row {idx+1}: base_freight_usd is not a valid number.")

        try:
            trans = int(row.get("transshipments", 0))
            if trans < 0:
                valid_mask.loc[idx] = False
                errors.append(f"Row {idx+1} ({row.get('route_id')}): transshipments must be >= 0, got {trans}.")
        except (ValueError, TypeError):
            valid_mask.loc[idx] = False
            errors.append(f"Row {idx+1}: transshipments is not a valid integer.")
            trans = 0

        # 6. Route Type & Transshipment Consistency
        rtype = str(row.get("route_type", "")).strip().capitalize()
        if rtype not in ["Direct", "Transshipment"]:
            valid_mask.loc[idx] = False
            errors.append(f"Row {idx+1} ({row.get('route_id')}): route_type must be 'Direct' or 'Transshipment', got '{row.get('route_type')}'.")
        else:
            if rtype == "Direct" and trans != 0:
                valid_mask.loc[idx] = False
                errors.append(f"Row {idx+1} ({row.get('route_id')}): Direct route must have 0 transshipments, got {trans}.")
            elif rtype == "Transshipment" and trans < 1:
                valid_mask.loc[idx] = False
                errors.append(f"Row {idx+1} ({row.get('route_id')}): Transshipment route must have >= 1 transshipment, got {trans}.")

    total_records = len(df)
    valid_records = int(valid_mask.sum())
    invalid_records = total_records - valid_records

    stats = {
        "total_records": total_records,
        "valid_records": valid_records,
        "invalid_records": invalid_records,
        "error_count": len(errors)
    }

    is_valid = (len(errors) == 0 and invalid_records == 0)
    return is_valid, errors, stats

import re
import math
import pandas as pd
from typing import List, Dict, Any, Optional, Tuple

# Canonical maritime port coordinates: Port Name -> (Latitude, Longitude)
PORT_COORDINATES: Dict[str, Tuple[float, float]] = {
    "Chennai": (13.08, 80.27),
    "Singapore": (1.29, 103.82),
    "Rotterdam": (51.92, 4.48),
    "Mumbai": (18.95, 72.85),
    "Hamburg": (53.55, 9.99),
    "Shanghai": (31.23, 121.47),
    "Los Angeles": (33.74, -118.24),
    "Dubai": (25.20, 55.27),
    "Jebel Ali": (25.01, 55.06),
    "Antwerp": (51.22, 4.40),
    "Busan": (35.18, 129.07),
    "Port Klang": (3.00, 101.40),
    "Colombo": (6.93, 79.86),
    "Santos": (-23.96, -46.33),
    "New York": (40.71, -74.00),
    "New York/New Jersey": (40.71, -74.00),
    "Genoa": (44.41, 8.93),
    "Tokyo": (35.68, 139.69),
    "Hong Kong": (22.31, 114.16),
    "Felixstowe": (51.96, 1.35),
    "Ningbo": (29.87, 121.55),
    "Valencia": (39.46, -0.37),
    "Barcelona": (41.38, 2.17),
    "Qingdao": (36.06, 120.38),
    "Vancouver": (49.28, -123.12),
    "Sydney": (-33.86, 151.20),
    "Alexandria": (31.20, 29.91),
    "Jeddah": (21.48, 39.19),
    "Tanger Med": (35.89, -5.50),
    "Tangier": (35.75, -5.80),
    "Algeciras": (36.14, -5.45),
    "Kaohsiung": (22.62, 120.30),
    "Tanjung Pelepas": (1.36, 103.55),
    "Nhava Sheva": (18.95, 72.95),
    "Mundra": (22.84, 69.71),
    "Kochi": (9.96, 76.27),
    "Kolkata": (22.54, 88.31),
    "Visakhapatnam": (17.69, 83.29),
    "Long Beach": (33.75, -118.22),
    "Oakland": (37.80, -122.28),
    "Seattle": (47.60, -122.33),
    "Savannah": (32.08, -81.09),
    "Charleston": (32.78, -79.93),
    "Norfolk": (36.85, -76.29),
    "Houston": (29.76, -95.36),
    "Piraeus": (37.94, 23.64),
    "Le Havre": (49.49, 0.11),
    "Marseille": (43.30, 5.37),
    "Bremerhaven": (53.54, 8.58),
    "Southampton": (50.90, -1.40),
    "Shenzhen": (22.54, 114.05),
    "Guangzhou": (23.13, 113.26),
    "Manila": (14.60, 120.97),
    "Jakarta": (-6.10, 106.88),
    "Bangkok": (13.76, 100.50),
    "Laem Chabang": (13.08, 100.89),
    "Hai Phong": (20.84, 106.68),
    "Ho Chi Minh City": (10.78, 106.70),
    "Yokohama": (35.44, 139.64),
    "Melbourne": (-37.81, 144.96),
    "Brisbane": (-27.47, 153.03),
    "Fremantle": (-32.05, 115.74),
    "Auckland": (-36.85, 174.76),
    "Durban": (-29.86, 31.02),
    "Cape Town": (-33.92, 18.42),
    "Mombasa": (-4.04, 39.67),
    "Lagos": (6.45, 3.40),
    "Tema": (5.67, -0.02),
    "Dammam": (26.43, 50.10),
    "Salalah": (17.02, 54.09),
    "Khalifa Port": (24.78, 54.65),
    "Buenos Aires": (-34.60, -58.38),
    "Rio de Janeiro": (-22.91, -43.17),
    "Callao": (-12.06, -77.15),
    "Valparaiso": (-33.05, -71.62),
    "Cartagena": (10.39, -75.48),
    "Colon": (9.36, -79.90),
    "Montreal": (45.50, -73.57),
}

# UN/LOCODE mapping for verified maritime codes
UNLOCODE_MAP: Dict[str, str] = {
    "INMAA": "Chennai",
    "SGSIN": "Singapore",
    "NLRTM": "Rotterdam",
    "INBOM": "Mumbai",
    "DEHAM": "Hamburg",
    "CNSHA": "Shanghai",
    "USLAX": "Los Angeles",
    "AEJEA": "Jebel Ali",
    "BEANR": "Antwerp",
    "KRBUS": "Busan",
    "MYPKG": "Port Klang",
    "LKCMB": "Colombo",
    "BRSSZ": "Santos",
    "USNYC": "New York",
    "ITGOA": "Genoa",
    "JPTYO": "Tokyo",
    "HKHKG": "Hong Kong",
    "GBFXT": "Felixstowe",
    "CNNGB": "Ningbo",
    "ESVLC": "Valencia",
    "ESBCN": "Barcelona",
    "CNTAO": "Qingdao",
    "CAVAN": "Vancouver",
    "AUSYD": "Sydney",
    "EGALY": "Alexandria",
    "SAJED": "Jeddah",
    "MATNG": "Tanger Med",
    "ESALG": "Algeciras",
    "TWKHH": "Kaohsiung",
    "MYTPP": "Tanjung Pelepas",
}

# Quick case-insensitive port name lookup
CANONICAL_PORTS_BY_LOWER: Dict[str, str] = {
    name.lower(): name for name in PORT_COORDINATES
}


def _parse_dms_coordinate(coord_str: str) -> Optional[Tuple[float, float]]:
    """
    Parses degrees-minutes-seconds strings like "13°05'N, 80°17'E" or "1°17'N, 103°51'E".
    Returns (latitude, longitude) as decimal floats.
    """
    pattern = r"(\d+(?:\.\d+)?)\s*°\s*(\d+(?:\.\d+)?)?\s*'?\s*([NSns])\s*[,/ ]+\s*(\d+(?:\.\d+)?)\s*°\s*(\d+(?:\.\d+)?)?\s*'?\s*([EWew])"
    match = re.search(pattern, coord_str)
    if match:
        lat_deg = float(match.group(1))
        lat_min = float(match.group(2) or 0.0)
        lat_dir = match.group(3).upper()
        lat = lat_deg + (lat_min / 60.0)
        if lat_dir == "S":
            lat = -lat

        lon_deg = float(match.group(4))
        lon_min = float(match.group(5) or 0.0)
        lon_dir = match.group(6).upper()
        lon = lon_deg + (lon_min / 60.0)
        if lon_dir == "W":
            lon = -lon

        return (lat, lon)
    return None


def _parse_decimal_coordinate(coord_str: str) -> Optional[Tuple[float, float]]:
    """
    Parses decimal coordinate strings like "13.08, 80.27" or "[80.27, 13.08]".
    Returns (num1, num2) as floats.
    """
    # Clean enclosing brackets/parentheses
    cleaned = re.sub(r"[\[\]\(\)]", "", coord_str).strip()
    parts = re.split(r"[,/ ]+", cleaned)
    if len(parts) == 2:
        try:
            return (float(parts[0]), float(parts[1]))
        except ValueError:
            return None
    return None


def _resolve_coordinates_to_port(c1: float, c2: float, max_tolerance_deg: float = 1.0) -> Optional[str]:
    """
    Matches coordinate pairs to the nearest canonical maritime port.
    Evaluates both (lat, lon) and (lon, lat) pairings to support arbitrary ordering.
    """
    best_port: Optional[str] = None
    min_dist = float("inf")

    for port_name, (plat, plon) in PORT_COORDINATES.items():
        # Case A: (c1 = lat, c2 = lon)
        d_a = math.hypot(plat - c1, plon - c2)
        if d_a < min_dist:
            min_dist = d_a
            best_port = port_name

        # Case B: (c1 = lon, c2 = lat)
        d_b = math.hypot(plat - c2, plon - c1)
        if d_b < min_dist:
            min_dist = d_b
            best_port = port_name

    if min_dist <= max_tolerance_deg:
        return best_port
    return None


def normalize_port_name(port: Optional[str]) -> str:
    """
    Normalizes a port identifier or coordinates to its verified canonical maritime port name:
    1. Handles empty or null strings.
    2. Resolves UN/LOCODE identifiers (e.g., 'INMAA' -> 'Chennai', 'SGSIN' -> 'Singapore').
    3. Resolves geographical coordinates (decimal or DMS) to nearest canonical port within tolerance.
    4. Matches known canonical port names case-insensitively.
    5. Applies standard formatting to text (strips excess whitespace, title-cases).
    """
    if not port:
        return ""

    raw = str(port).strip()
    if not raw:
        return ""

    # 1. Check UN/LOCODE match
    raw_upper = raw.upper()
    if raw_upper in UNLOCODE_MAP:
        return UNLOCODE_MAP[raw_upper]

    # 2. Check DMS coordinates format (e.g. 13°05'N, 80°17'E)
    dms = _parse_dms_coordinate(raw)
    if dms:
        resolved = _resolve_coordinates_to_port(dms[0], dms[1])
        if resolved:
            return resolved

    # 3. Check decimal coordinates format (e.g. "13.08, 80.27" or "[80.27, 13.08]")
    decimal_coords = _parse_decimal_coordinate(raw)
    if decimal_coords:
        resolved = _resolve_coordinates_to_port(decimal_coords[0], decimal_coords[1])
        if resolved:
            return resolved

    # 4. Check case-insensitive match against canonical ports
    raw_lower = raw.lower()
    if raw_lower in CANONICAL_PORTS_BY_LOWER:
        return CANONICAL_PORTS_BY_LOWER[raw_lower]

    # Check common port aliases (e.g. "Singapore Port" -> "Singapore", "Chennai Port" -> "Chennai")
    for canonical_name in PORT_COORDINATES:
        c_lower = canonical_name.lower()
        if raw_lower == f"{c_lower} port" or raw_lower == f"port of {c_lower}":
            return canonical_name

    # 5. Fallback: normalize whitespace and title-case
    cleaned = re.sub(r"\s+", " ", raw)
    parts = cleaned.split(" ")
    return " ".join([p.capitalize() if not (p.isupper() and len(p) <= 3) else p for p in parts])


def match_routes(
    df: pd.DataFrame,
    origin: str,
    destination: str
) -> pd.DataFrame:
    """
    Discovers routes exactly matching normalized origin and destination (case-insensitive).
    Returns a filtered pandas DataFrame.
    """
    if df is None or df.empty:
        return pd.DataFrame()

    norm_origin = normalize_port_name(origin).lower()
    norm_dest = normalize_port_name(destination).lower()

    if not norm_origin or not norm_dest:
        return pd.DataFrame()

    # Case-insensitive string matching on normalized columns
    origin_matches = df["origin"].astype(str).str.strip().str.lower() == norm_origin
    dest_matches = df["destination"].astype(str).str.strip().str.lower() == norm_dest

    matched_df = df[origin_matches & dest_matches].copy()
    return matched_df

import threading
from datetime import datetime, timezone, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, Optional, Tuple, Any
import httpx
from pydantic import BaseModel

from app.core.config import settings

# ISO 4217 currency mapping by country name (lowercased) and ISO 3166-1 alpha-2 code
COUNTRY_TO_CURRENCY: Dict[str, str] = {
    "india": "INR",
    "in": "INR",
    "united states": "USD",
    "united states of america": "USD",
    "usa": "USD",
    "us": "USD",
    "germany": "EUR",
    "de": "EUR",
    "netherlands": "EUR",
    "nl": "EUR",
    "france": "EUR",
    "fr": "EUR",
    "italy": "EUR",
    "it": "EUR",
    "spain": "EUR",
    "es": "EUR",
    "belgium": "EUR",
    "be": "EUR",
    "greece": "EUR",
    "gr": "EUR",
    "united kingdom": "GBP",
    "uk": "GBP",
    "gb": "GBP",
    "japan": "JPY",
    "jp": "JPY",
    "singapore": "SGD",
    "sg": "SGD",
    "uae": "AED",
    "united arab emirates": "AED",
    "ae": "AED",
    "australia": "AUD",
    "au": "AUD",
    "canada": "CAD",
    "ca": "CAD",
    "china": "CNY",
    "cn": "CNY",
    "hong kong": "HKD",
    "hk": "HKD",
    "south korea": "KRW",
    "korea": "KRW",
    "kr": "KRW",
    "malaysia": "MYR",
    "my": "MYR",
    "indonesia": "IDR",
    "id": "IDR",
    "thailand": "THB",
    "th": "THB",
    "vietnam": "VND",
    "vn": "VND",
    "brazil": "BRL",
    "br": "BRL",
    "south africa": "ZAR",
    "za": "ZAR",
    "saudi arabia": "SAR",
    "sa": "SAR",
    "sri lanka": "LKR",
    "lk": "LKR",
}

CURRENCY_DECIMALS: Dict[str, int] = {
    "JPY": 0,
    "KRW": 0,
    "VND": 0,
    "IDR": 0,
}

CURRENCY_SYMBOLS: Dict[str, str] = {
    "USD": "$",
    "INR": "₹",
    "EUR": "€",
    "GBP": "£",
    "JPY": "¥",
    "SGD": "S$",
    "AED": "AED ",
    "AUD": "A$",
    "CAD": "C$",
    "CNY": "¥",
    "HKD": "HK$",
    "KRW": "₩",
    "MYR": "RM",
    "BRL": "R$",
    "ZAR": "R",
    "SAR": "SAR ",
}


class CurrencyConversionResult(BaseModel):
    base_currency: str = "USD"
    display_currency: str = "USD"
    original_amount: Decimal
    exchange_rate: Decimal = Decimal("1.000000")
    converted_amount: Decimal
    formatted_amount: str
    exchange_rate_source: str
    fx_data_status: str = "USD_BASE"  # LIVE_PROVIDER | CACHED_PROVIDER | MOCK_TEST | USD_BASE | USD_FALLBACK
    exchange_rate_timestamp: Optional[datetime] = None
    rate_age_seconds: int = 0
    is_fallback_usd: bool = False
    is_stale: bool = False
    warning_message: Optional[str] = None


class ExchangeRateProviderError(Exception):
    pass


class CurrencyService:
    _cache_lock = threading.Lock()
    _cached_rates: Dict[str, Decimal] = {}
    _cached_source: str = ""
    _cached_timestamp: Optional[datetime] = None
    _cache_expires_at: Optional[datetime] = None

    @staticmethod
    def resolve_currency_for_country(country: Optional[str], country_code: Optional[str] = None) -> str:
        """Maps a country name or ISO alpha-2 country code to an ISO 4217 currency code. Defaults to USD."""
        if country_code:
            code_key = country_code.strip().lower()
            if code_key in COUNTRY_TO_CURRENCY:
                return COUNTRY_TO_CURRENCY[code_key]
        if country:
            country_key = country.strip().lower()
            if country_key in COUNTRY_TO_CURRENCY:
                return COUNTRY_TO_CURRENCY[country_key]
        return "USD"

    @staticmethod
    def reverse_geocode_country(latitude: float, longitude: float) -> Tuple[Optional[str], Optional[str]]:
        """
        Resolves browser-provided latitude/longitude to (country_name, country_code)
        via external reverse-geocoding API. Does NOT persist coordinates.
        """
        if latitude < -90 or latitude > 90 or longitude < -180 or longitude > 180:
            raise ValueError("Invalid latitude or longitude range.")

        params = {
            "lat": str(latitude),
            "lon": str(longitude),
            "format": "json",
            "zoom": "3",
            "addressdetails": "1",
        }
        headers = {"User-Agent": "FreightQuoteAI-MaritimeBrokerage/1.0"}
        try:
            resp = httpx.get(
                settings.REVERSE_GEOCODE_API_URL,
                params=params,
                headers=headers,
                timeout=5.0,
            )
            resp.raise_for_status()
            payload = resp.json()
            address = payload.get("address", {}) if isinstance(payload, dict) else {}
            country_name = address.get("country")
            country_code = address.get("country_code")
            return (
                str(country_name).strip() if country_name else None,
                str(country_code).strip().upper() if country_code else None,
            )
        except Exception as exc:
            raise ExchangeRateProviderError(f"Reverse geocoding failed: {exc}") from exc

    @classmethod
    def clear_cache(cls) -> None:
        with cls._cache_lock:
            cls._cached_rates = {}
            cls._cached_source = ""
            cls._cached_timestamp = None
            cls._cache_expires_at = None

    @classmethod
    def fetch_usd_exchange_rates(cls, force_refresh: bool = False) -> Tuple[Dict[str, Decimal], str, datetime, bool, str, int]:
        """
        Fetches USD-based exchange rates from configured backend API and caches them.
        Returns (rates_dict, source_label, retrieval_timestamp, is_stale, fx_data_status, age_seconds).
        Never invents exchange rates. Raises ExchangeRateProviderError if unavailable.
        """
        now = datetime.now(timezone.utc)
        with cls._cache_lock:
            if (
                not force_refresh
                and cls._cached_rates
                and cls._cache_expires_at is not None
                and now < cls._cache_expires_at
                and cls._cached_timestamp is not None
            ):
                age_sec = max(0, int((now - cls._cached_timestamp).total_seconds()))
                return (
                    cls._cached_rates,
                    f"{cls._cached_source} (cached {age_sec}s ago)",
                    cls._cached_timestamp,
                    False,
                    "CACHED_PROVIDER",
                    age_sec,
                )

        headers: Dict[str, str] = {"User-Agent": "FreightQuoteAI-CurrencyService/1.0"}
        if settings.EXCHANGE_RATE_API_KEY:
            headers["Authorization"] = f"Bearer {settings.EXCHANGE_RATE_API_KEY}"

        try:
            resp = httpx.get(settings.EXCHANGE_RATE_API_URL, headers=headers, timeout=5.0)
            resp.raise_for_status()
            data: Dict[str, Any] = resp.json()

            raw_rates = data.get("rates") or data.get("conversion_rates")
            if not isinstance(raw_rates, dict) or not raw_rates:
                raise ExchangeRateProviderError("Exchange rate provider response contained no rate map.")

            parsed_rates: Dict[str, Decimal] = {}
            for code, val in raw_rates.items():
                try:
                    dec_val = Decimal(str(val))
                    if dec_val > Decimal("0"):
                        parsed_rates[str(code).upper()] = dec_val
                except Exception:
                    continue

            parsed_rates["USD"] = Decimal("1.0")
            source_name = f"Live FX Provider ({settings.EXCHANGE_RATE_API_URL.split('/')[2]})"
            ttl = max(60, int(settings.EXCHANGE_RATE_CACHE_TTL_SECONDS))

            with cls._cache_lock:
                cls._cached_rates = parsed_rates
                cls._cached_source = f"External FX Provider ({settings.EXCHANGE_RATE_API_URL.split('/')[2]})"
                cls._cached_timestamp = now
                cls._cache_expires_at = now + timedelta(seconds=ttl)

            return parsed_rates, source_name, now, False, "LIVE_PROVIDER", 0

        except Exception as exc:
            raise ExchangeRateProviderError(f"Unable to retrieve live USD exchange rates: {exc}") from exc

    @classmethod
    def get_rate_for_currency(cls, target_currency: str) -> Tuple[Decimal, str, datetime, bool, str, int]:
        currency_code = (target_currency or "USD").strip().upper()
        if len(currency_code) != 3 or not currency_code.isalpha():
            raise ValueError(f"Invalid ISO 4217 currency code: '{target_currency}'")

        if currency_code == "USD":
            return Decimal("1.000000"), "USD Base Currency", datetime.now(timezone.utc), False, "USD_BASE", 0

        rates, source, ts, is_stale, fx_status, age_sec = cls.fetch_usd_exchange_rates()
        if currency_code not in rates:
            raise ExchangeRateProviderError(f"Exchange rate for currency '{currency_code}' is unavailable from provider.")

        return rates[currency_code], source, ts, is_stale, fx_status, age_sec

    @staticmethod
    def format_currency(amount: Decimal, currency_code: str) -> str:
        code = (currency_code or "USD").upper()
        decimals = CURRENCY_DECIMALS.get(code, 2)
        symbol = CURRENCY_SYMBOLS.get(code, f"{code} ")
        if decimals == 0:
            return f"{symbol}{amount:,.0f}"
        return f"{symbol}{amount:,.2f}"

    @classmethod
    def convert_usd_amount(
        cls,
        usd_amount: Decimal,
        target_currency: Optional[str] = "USD",
        rate_override: Optional[Decimal] = None,
        source_override: Optional[str] = None,
        timestamp_override: Optional[datetime] = None,
        fallback_to_usd_on_error: bool = True,
    ) -> CurrencyConversionResult:
        """
        Converts a USD amount to target_currency using Decimal arithmetic.
        Explicitly distinguishes live provider, cached provider, mock override, and USD fallback.
        """
        orig_usd = usd_amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        code = (target_currency or "USD").strip().upper()

        if len(code) != 3 or not code.isalpha():
            if not fallback_to_usd_on_error:
                raise ValueError(f"Invalid currency code: '{target_currency}'")
            return CurrencyConversionResult(
                base_currency="USD",
                display_currency="USD",
                original_amount=orig_usd,
                exchange_rate=Decimal("1.000000"),
                converted_amount=orig_usd,
                formatted_amount=cls.format_currency(orig_usd, "USD"),
                exchange_rate_source="USD Fallback (Invalid target currency)",
                fx_data_status="USD_FALLBACK",
                exchange_rate_timestamp=datetime.now(timezone.utc),
                is_fallback_usd=True,
                warning_message=f"Invalid currency code '{target_currency}'; displayed in USD.",
            )

        if code == "USD":
            now = timestamp_override or datetime.now(timezone.utc)
            return CurrencyConversionResult(
                base_currency="USD",
                display_currency="USD",
                original_amount=orig_usd,
                exchange_rate=Decimal("1.000000"),
                converted_amount=orig_usd,
                formatted_amount=cls.format_currency(orig_usd, "USD"),
                exchange_rate_source=source_override or "USD Base Currency",
                fx_data_status="USD_BASE",
                exchange_rate_timestamp=now,
                is_fallback_usd=False,
            )

        try:
            if rate_override is not None:
                if rate_override <= Decimal("0"):
                    raise ValueError("Exchange rate must be greater than zero.")
                rate = Decimal(str(rate_override))
                source = source_override or "Test / Mock Exchange Rate Override"
                ts = timestamp_override or datetime.now(timezone.utc)
                is_stale = False
                fx_status = "MOCK_TEST"
                age_sec = 0
            else:
                rate, source, ts, is_stale, fx_status, age_sec = cls.get_rate_for_currency(code)

            decimals = CURRENCY_DECIMALS.get(code, 2)
            quant = Decimal("1") if decimals == 0 else Decimal("0.01")
            converted = (orig_usd * rate).quantize(quant, rounding=ROUND_HALF_UP)

            return CurrencyConversionResult(
                base_currency="USD",
                display_currency=code,
                original_amount=orig_usd,
                exchange_rate=rate.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP),
                converted_amount=converted,
                formatted_amount=cls.format_currency(converted, code),
                exchange_rate_source=source,
                fx_data_status=fx_status,
                exchange_rate_timestamp=ts,
                rate_age_seconds=age_sec,
                is_fallback_usd=False,
                is_stale=is_stale,
            )

        except Exception as exc:
            if not fallback_to_usd_on_error:
                raise
            now = datetime.now(timezone.utc)
            return CurrencyConversionResult(
                base_currency="USD",
                display_currency="USD",
                original_amount=orig_usd,
                exchange_rate=Decimal("1.000000"),
                converted_amount=orig_usd,
                formatted_amount=cls.format_currency(orig_usd, "USD"),
                exchange_rate_source=f"USD Fallback (FX unavailable for {code})",
                fx_data_status="USD_FALLBACK",
                exchange_rate_timestamp=now,
                is_fallback_usd=True,
                warning_message=f"Exchange rate unavailable for {code}: {exc}. Displaying original USD quotation.",
            )

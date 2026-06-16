"""
data_fetcher.py
----------------
Fetches Consumer Price Inflation (annual %) data from the World Bank API
(indicator: FP.CPI.TOTL.ZG) for one or more countries, with local CSV caching
so the dashboard doesn't need to hit the API on every run.
"""

import os
import time
import requests
import pandas as pd

WB_BASE_URL = "https://api.worldbank.org/v2/country/{codes}/indicator/{indicator}"
INDICATOR = "FP.CPI.TOTL.ZG"  # Inflation, consumer prices (annual %)

CACHE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data_cache")
CACHE_FILE = os.path.join(CACHE_DIR, "inflation_data.csv")

# Common countries -> ISO3 codes used by the World Bank API.
# Feel free to add more countries here; the World Bank uses standard
# ISO 3166-1 alpha-3 codes for most countries.
COUNTRIES = {
    "United States": "USA",
    "India": "IND",
    "China": "CHN",
    "United Kingdom": "GBR",
    "Germany": "DEU",
    "France": "FRA",
    "Japan": "JPN",
    "Brazil": "BRA",
    "Russia": "RUS",
    "South Africa": "ZAF",
    "Canada": "CAN",
    "Australia": "AUS",
    "Italy": "ITA",
    "Mexico": "MEX",
    "Indonesia": "IDN",
    "Saudi Arabia": "SAU",
    "Turkey": "TUR",
    "South Korea": "KOR",
    "Argentina": "ARG",
    "Nigeria": "NGA",
    "Pakistan": "PAK",
    "Bangladesh": "BGD",
    "Egypt": "EGY",
    "Vietnam": "VNM",
    "Spain": "ESP",
    "Netherlands": "NLD",
    "Switzerland": "CHE",
    "Sweden": "SWE",
    "Singapore": "SGP",
    "United Arab Emirates": "ARE",
}


def _fetch_country(code, start_year=1960, end_year=2025, per_page=1000):
    """Fetch raw inflation data for a single country code from the World Bank API."""
    url = WB_BASE_URL.format(codes=code, indicator=INDICATOR)
    params = {
        "format": "json",
        "date": f"{start_year}:{end_year}",
        "per_page": per_page,
    }
    resp = requests.get(url, params=params, timeout=30)
    resp.raise_for_status()
    payload = resp.json()

    if len(payload) < 2 or payload[1] is None:
        return pd.DataFrame(columns=["country", "country_code", "year", "inflation"])

    records = []
    for entry in payload[1]:
        if entry["value"] is None:
            continue
        records.append({
            "country": entry["country"]["value"],
            "country_code": entry["countryiso3code"],
            "year": int(entry["date"]),
            "inflation": float(entry["value"]),
        })
    return pd.DataFrame(records)


def fetch_inflation_data(countries=None, force_refresh=False):
    """
    Returns a long-format DataFrame with columns:
        country, country_code, year, inflation

    Results are cached to a local CSV (data_cache/inflation_data.csv) so
    repeated runs don't need to re-download from the World Bank.

    Parameters
    ----------
    countries : list[str] or None
        List of country names (keys of COUNTRIES). If None, fetches all
        countries defined in COUNTRIES.
    force_refresh : bool
        If True, ignores the cache and re-downloads everything.
    """
    if countries is None:
        countries = list(COUNTRIES.keys())

    os.makedirs(CACHE_DIR, exist_ok=True)

    cached = pd.DataFrame(columns=["country", "country_code", "year", "inflation"])
    missing = countries

    if os.path.exists(CACHE_FILE) and not force_refresh:
        cached = pd.read_csv(CACHE_FILE)
        cached_countries = set(cached["country"].unique())
        missing = [c for c in countries if c not in cached_countries]
        if not missing:
            return cached[cached["country"].isin(countries)].copy()

    frames = [cached] if not cached.empty else []
    for name in missing:
        code = COUNTRIES.get(name)
        if code is None:
            continue
        try:
            df = _fetch_country(code)
            if df.empty:
                continue
            df["country"] = name  # use our friendly display name
            frames.append(df)
            time.sleep(0.2)  # be polite to the API
        except Exception as e:
            print(f"Warning: failed to fetch data for {name}: {e}")

    if not frames:
        raise RuntimeError(
            "Could not fetch inflation data from the World Bank API and no "
            "cached data was found. Check your internet connection."
        )

    combined = pd.concat(frames, ignore_index=True)
    combined = (
        combined.drop_duplicates(subset=["country", "year"])
        .sort_values(["country", "year"])
        .reset_index(drop=True)
    )
    combined.to_csv(CACHE_FILE, index=False)

    return combined[combined["country"].isin(countries)].copy()


if __name__ == "__main__":
    data = fetch_inflation_data()
    print(data.head(20))
    print(f"\nTotal rows: {len(data)}")
    print(f"Countries: {sorted(data['country'].unique())}")

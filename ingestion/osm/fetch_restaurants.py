"""
OpenStreetMap Overpass API — İstanbul ilçe bazlı yeme-içme mekanları.
Restoran, kafe, lokanta, balık restoranı, pastane, bar vb.
Her mekan için isim, mutfak türü, adres, koordinat çekilir.

Hedef: raw.osm_restaurants

Kullanım:
    python ingestion/osm/fetch_restaurants.py
"""
import time
import logging
import requests
import pandas as pd
from sqlalchemy import text
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed

import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), "..", ".."))
from ingestion.utils.db import get_engine

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

OVERPASS_MIRRORS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.openstreetmap.ru/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]

ISTANBUL_DISTRICTS = [
    "Adalar", "Arnavutköy", "Ataşehir", "Avcılar", "Bağcılar",
    "Bahçelievler", "Bakırköy", "Başakşehir", "Bayrampaşa", "Beşiktaş",
    "Beykoz", "Beylikdüzü", "Beyoğlu", "Büyükçekmece", "Çatalca",
    "Çekmeköy", "Esenler", "Esenyurt", "Eyüpsultan", "Fatih",
    "Gaziosmanpaşa", "Güngören", "Kadıköy", "Kağıthane", "Kartal",
    "Küçükçekmece", "Maltepe", "Pendik", "Sancaktepe", "Sarıyer",
    "Şile", "Silivri", "Şişli", "Sultanbeyli", "Sultangazi",
    "Tuzla", "Ümraniye", "Üsküdar", "Zeytinburnu"
]

# OSM mutfak tag → Türkçe kategori
CUISINE_TR = {
    "turkish":        "Türk Mutfağı",
    "kebab":          "Kebap",
    "fish":           "Balık",
    "seafood":        "Deniz Ürünleri",
    "pizza":          "Pizza",
    "italian":        "İtalyan",
    "burger":         "Burger",
    "chicken":        "Tavuk",
    "breakfast":      "Kahvaltı",
    "sushi":          "Sushi",
    "chinese":        "Çin Mutfağı",
    "indian":         "Hint Mutfağı",
    "cafe":           "Kafe",
    "coffee_shop":    "Kafe",
    "tea":            "Çay Evi",
    "dessert":        "Tatlı/Pastane",
    "ice_cream":      "Dondurma",
    "regional":       "Yöresel",
    "international":  "Uluslararası",
}

AMENITY_TYPES = [
    ("amenity", "restaurant"),
    ("amenity", "cafe"),
    ("amenity", "fast_food"),
    ("amenity", "bar"),
    ("amenity", "pub"),
    ("shop",    "bakery"),
    ("shop",    "pastry"),
    ("amenity", "ice_cream"),
]

AMENITY_TR = {
    "restaurant": "Restoran",
    "cafe":       "Kafe",
    "fast_food":  "Fast Food",
    "bar":        "Bar",
    "pub":        "Pub",
    "bakery":     "Fırın",
    "pastry":     "Pastane",
    "ice_cream":  "Dondurma",
}


def build_query(district: str) -> str:
    tag_lines = []
    for key, val in AMENITY_TYPES:
        for osm_type in ["node", "way"]:
            tag_lines.append(f'  {osm_type}["{key}"="{val}"](area.searchArea);')
    return f"""
[out:json][timeout:60];
area["name"="{district}"]["admin_level"="6"]["boundary"="administrative"]->.searchArea;
(
{chr(10).join(tag_lines)}
);
out center tags;
"""


def classify(tags: dict) -> tuple[str, str]:
    """(amenity_type_tr, cuisine_tr) döner."""
    amenity = tags.get("amenity") or tags.get("shop", "")
    amenity_tr = AMENITY_TR.get(amenity, "Yeme-İçme")

    cuisine_raw = tags.get("cuisine", "")
    # Birden fazla mutfak olabilir: "turkish;kebab"
    for part in cuisine_raw.split(";"):
        part = part.strip().lower()
        if part in CUISINE_TR:
            return amenity_tr, CUISINE_TR[part]
    return amenity_tr, ""


def fetch_district(district: str) -> list[dict]:
    query = build_query(district)
    last_err = None
    for mirror in OVERPASS_MIRRORS:
        try:
            r = requests.post(mirror, data={"data": query}, timeout=65)
            r.raise_for_status()
            elements = r.json().get("elements", [])
            results = []
            for el in elements:
                tags = el.get("tags", {})
                name = tags.get("name") or tags.get("name:tr") or tags.get("name:en")
                if not name:
                    continue
                lat = el.get("lat") or (el.get("center") or {}).get("lat")
                lon = el.get("lon") or (el.get("center") or {}).get("lon")
                amenity_tr, cuisine_tr = classify(tags)
                results.append({
                    "district_name":  district,
                    "city_name":      "İstanbul",
                    "name":           name,
                    "amenity_type":   amenity_tr,
                    "cuisine":        cuisine_tr,
                    "address":        tags.get("addr:street", "") + (
                        (" No:" + tags.get("addr:housenumber", "")) if tags.get("addr:housenumber") else ""
                    ),
                    "phone":          tags.get("phone") or tags.get("contact:phone", ""),
                    "website":        tags.get("website") or tags.get("contact:website", ""),
                    "opening_hours":  tags.get("opening_hours", ""),
                    "lat":            lat,
                    "lon":            lon,
                    "osm_id":         str(el.get("id", "")),
                })
            logger.info(f"  {district}: {len(results)} mekan")
            return results
        except Exception as e:
            last_err = e
            time.sleep(2)
    logger.warning(f"  {district}: BAŞARISIZ — {last_err}")
    return []


def create_table() -> None:
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS raw.osm_restaurants (
                id            SERIAL PRIMARY KEY,
                district_name VARCHAR(100) NOT NULL,
                city_name     VARCHAR(100) NOT NULL DEFAULT 'İstanbul',
                name          VARCHAR(500) NOT NULL,
                amenity_type  VARCHAR(100),
                cuisine       VARCHAR(200),
                address       VARCHAR(500),
                phone         VARCHAR(100),
                website       VARCHAR(500),
                opening_hours VARCHAR(300),
                lat           NUMERIC(10, 6),
                lon           NUMERIC(10, 6),
                osm_id        VARCHAR(50),
                fetched_at    TIMESTAMP DEFAULT NOW()
            )
        """))
    logger.info("Tablo hazır: raw.osm_restaurants")


def main() -> None:
    create_table()
    all_rows = []
    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = {executor.submit(fetch_district, d): d for d in ISTANBUL_DISTRICTS}
        for future in as_completed(futures):
            all_rows.extend(future.result())
            time.sleep(0.3)

    if not all_rows:
        logger.error("Hiç veri çekilemedi!")
        return

    df = pd.DataFrame(all_rows)
    df["fetched_at"] = datetime.now(timezone.utc)

    logger.info(f"\nToplam {len(df)} mekan, {df['district_name'].nunique()} ilçe")
    logger.info(df.groupby("amenity_type")["name"].count().to_string())

    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM raw.osm_restaurants"))
        df.to_sql("osm_restaurants", schema="raw", con=conn, if_exists="append", index=False)
    logger.info(f"✓ {len(df)} yeme-içme mekanı kaydedildi.")


if __name__ == "__main__":
    main()

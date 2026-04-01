"""
OpenStreetMap Overpass API — İstanbul ilçe bazlı kültürel mekanlar.
Müze, galeri, anıt, tarihi yer, tiyatro, sinema, sanat merkezi.
Her mekan için isim, tür, ilçe, koordinat bilgisi çekilir.

Hedef: raw.osm_cultural_places

Kullanım:
    python ingestion/osm/fetch_museums.py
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

# Kültürel mekan türleri: (OSM tag key, OSM tag value, Türkçe kategori)
CULTURAL_TAGS = [
    ("tourism",  "museum",              "Müze"),
    ("tourism",  "gallery",             "Galeri"),
    ("tourism",  "attraction",          "Turistik Alan"),
    ("tourism",  "viewpoint",           "Seyir Terası"),
    ("historic", "monument",            "Anıt"),
    ("historic", "archaeological_site", "Arkeolojik Alan"),
    ("historic", "castle",              "Kale/Saray"),
    ("historic", "ruins",               "Tarihi Kalıntı"),
    ("historic", "building",            "Tarihi Yapı"),
    ("historic", "mosque",              "Tarihi Cami"),
    ("historic", "church",              "Tarihi Kilise"),
    ("historic", "synagogue",           "Tarihi Sinagog"),
    ("amenity",  "theatre",             "Tiyatro"),
    ("amenity",  "cinema",              "Sinema"),
    ("amenity",  "arts_centre",         "Sanat Merkezi"),
    ("amenity",  "place_of_worship",    "İbadet Yeri"),
    ("tourism",  "artwork",             "Sanat Eseri"),
    ("leisure",  "park",                "Park/Bahçe"),
]


def build_query(district: str) -> str:
    tag_unions = []
    for key, val, _ in CULTURAL_TAGS:
        tag_unions.append(f'  node["{key}"="{val}"](area.searchArea);')
        tag_unions.append(f'  way["{key}"="{val}"](area.searchArea);')
        tag_unions.append(f'  relation["{key}"="{val}"](area.searchArea);')

    return f"""
[out:json][timeout:60];
area["name"="{district}"]["admin_level"="6"]["boundary"="administrative"]->.searchArea;
(
{chr(10).join(tag_unions)}
);
out center tags;
"""


def determine_category(tags: dict) -> str:
    for key, val, label in CULTURAL_TAGS:
        if tags.get(key) == val:
            return label
    return "Kültürel"


def fetch_district(district: str) -> list[dict]:
    query = build_query(district)
    last_err = None

    for mirror in OVERPASS_MIRRORS:
        try:
            r = requests.post(mirror, data={"data": query}, timeout=60)
            r.raise_for_status()
            elements = r.json().get("elements", [])
            results = []
            for el in elements:
                tags = el.get("tags", {})
                name = (
                    tags.get("name")
                    or tags.get("name:tr")
                    or tags.get("name:en")
                    or tags.get("official_name")
                    or tags.get("alt_name")
                )
                if not name:
                    continue  # isim yoksa atla

                # Koordinat (node direkt, way/relation center'dan)
                lat = el.get("lat") or (el.get("center") or {}).get("lat")
                lon = el.get("lon") or (el.get("center") or {}).get("lon")

                results.append({
                    "district_name":  district,
                    "city_name":      "İstanbul",
                    "name":           name,
                    "category":       determine_category(tags),
                    "address":        tags.get("addr:street", "") + (
                        (" No:" + tags.get("addr:housenumber", "")) if tags.get("addr:housenumber") else ""
                    ),
                    "wikipedia":      tags.get("wikipedia", ""),
                    "wikidata":       tags.get("wikidata", ""),
                    "website":        tags.get("website") or tags.get("contact:website", ""),
                    "phone":          tags.get("phone") or tags.get("contact:phone", ""),
                    "opening_hours":  tags.get("opening_hours", ""),
                    "fee":            tags.get("fee", ""),
                    "description":    tags.get("description") or tags.get("description:tr", ""),
                    "image":          tags.get("image", ""),
                    "lat":            lat,
                    "lon":            lon,
                    "osm_id":         str(el.get("id", "")),
                    "osm_type":       el.get("type", ""),
                })
            logger.info(f"  {district}: {len(results)} mekan bulundu")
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
            CREATE TABLE IF NOT EXISTS raw.osm_cultural_places (
                id            SERIAL PRIMARY KEY,
                district_name VARCHAR(100) NOT NULL,
                city_name     VARCHAR(100) NOT NULL DEFAULT 'İstanbul',
                name          VARCHAR(500) NOT NULL,
                category      VARCHAR(100),
                address       VARCHAR(500),
                wikipedia     VARCHAR(300),
                wikidata      VARCHAR(50),
                website       VARCHAR(500),
                lat           NUMERIC(10, 6),
                lon           NUMERIC(10, 6),
                osm_id        VARCHAR(50),
                osm_type      VARCHAR(20),
                fetched_at    TIMESTAMP DEFAULT NOW()
            )
        """))
    logger.info("Tablo hazır: raw.osm_cultural_places")


def save_to_db(df: pd.DataFrame) -> None:
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM raw.osm_cultural_places"))
        df.to_sql("osm_cultural_places", schema="raw", con=conn, if_exists="append", index=False)
        conn.execute(text("""
            INSERT INTO raw.data_source_log (source_name, table_name, rows_loaded, status)
            VALUES ('OSM Cultural Places', 'raw.osm_cultural_places', :rows, 'success')
        """), {"rows": len(df)})
    logger.info(f"✓ {len(df)} kültürel mekan kaydedildi.")


def main() -> None:
    create_table()

    all_rows = []
    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = {executor.submit(fetch_district, d): d for d in ISTANBUL_DISTRICTS}
        for future in as_completed(futures):
            rows = future.result()
            all_rows.extend(rows)
            time.sleep(0.5)

    if not all_rows:
        logger.error("Hiç veri çekilemedi!")
        return

    df = pd.DataFrame(all_rows)
    df["fetched_at"] = datetime.now(timezone.utc)

    logger.info(f"\nToplam {len(df)} mekan, {df['district_name'].nunique()} ilçe")
    print(df.groupby(["district_name", "category"])["name"].count().unstack(fill_value=0).to_string())

    save_to_db(df)


if __name__ == "__main__":
    main()

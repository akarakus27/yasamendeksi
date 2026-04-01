"""
OpenStreetMap Overpass API — İstanbul ilçe bazlı trafik yoğunluk göstergeleri.
Çekilen veriler: trafik sinyali, kavşak, otoyol/ana yol uzunluğu

Kullanım:
    python ingestion/osm/fetch_traffic.py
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


def build_query(district: str) -> str:
    return f"""
    [out:json][timeout:60];
    area["name"="{district}"]["admin_level"="6"]["boundary"="administrative"]->.searchArea;
    (
      node["highway"="traffic_signals"](area.searchArea);
      node["highway"="crossing"](area.searchArea);
      way["highway"~"^(motorway|trunk|primary|secondary)$"](area.searchArea);
    );
    out body;
    """


def fetch_district(district: str) -> dict | None:
    query = build_query(district)
    for mirror in OVERPASS_MIRRORS:
        try:
            response = requests.post(mirror, data={"data": query}, timeout=65)
            response.raise_for_status()
            elements = response.json().get("elements", [])

            traffic_signals = sum(
                1 for e in elements
                if e.get("type") == "node" and e.get("tags", {}).get("highway") == "traffic_signals"
            )
            crossings = sum(
                1 for e in elements
                if e.get("type") == "node" and e.get("tags", {}).get("highway") == "crossing"
            )
            major_roads = sum(
                1 for e in elements
                if e.get("type") == "way"
            )

            logger.info(f"✓ {district} — {traffic_signals} sinyal, {crossings} kavşak, {major_roads} ana yol")
            return {
                "district_name": district,
                "city_name": "İstanbul",
                "traffic_signals": traffic_signals,
                "crossings": crossings,
                "major_roads": major_roads,
                "fetched_at": datetime.now(timezone.utc),
            }
        except requests.exceptions.Timeout:
            logger.warning(f"Timeout — {mirror} / {district}")
            time.sleep(2)
        except Exception as e:
            logger.error(f"Hata — {mirror} / {district}: {e}")
            time.sleep(2)
    return None


def create_table() -> None:
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS raw.osm_traffic (
                id               SERIAL PRIMARY KEY,
                district_name    VARCHAR(100) NOT NULL,
                city_name        VARCHAR(100) NOT NULL DEFAULT 'İstanbul',
                traffic_signals  INTEGER DEFAULT 0,
                crossings        INTEGER DEFAULT 0,
                major_roads      INTEGER DEFAULT 0,
                fetched_at       TIMESTAMP DEFAULT NOW()
            )
        """))
    logger.info("Tablo hazır: raw.osm_traffic")


def fetch_all(max_workers: int = 2) -> pd.DataFrame:
    records = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(fetch_district, d): d for d in ISTANBUL_DISTRICTS}
        done = 0
        for future in as_completed(futures):
            done += 1
            result = future.result()
            if result:
                records.append(result)
            logger.info(f"[{done}/{len(ISTANBUL_DISTRICTS)}] tamamlandı")
    return pd.DataFrame(records)


def save_to_db(df: pd.DataFrame) -> None:
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM raw.osm_traffic WHERE fetched_at::date = CURRENT_DATE"))
        df.to_sql("osm_traffic", schema="raw", con=conn, if_exists="append", index=False)
        conn.execute(text("""
            INSERT INTO raw.data_source_log (source_name, table_name, rows_loaded, status)
            VALUES ('OSM Traffic', 'raw.osm_traffic', :rows, 'success')
        """), {"rows": len(df)})
    logger.info(f"✓ {len(df)} satır kaydedildi.")


def main() -> None:
    create_table()
    logger.info("OSM trafik ingestion başlıyor...")
    df = fetch_all(max_workers=2)
    logger.info(f"Toplam {len(df)} ilçe çekildi.")
    save_to_db(df)
    print(df[["district_name", "traffic_signals", "crossings", "major_roads"]]
          .sort_values("traffic_signals", ascending=False).to_string(index=False))


if __name__ == "__main__":
    main()

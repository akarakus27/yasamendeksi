"""
OpenStreetMap Overpass API — İstanbul ilçe bazlı tesis sayıları çeker.
Her ilçe için tek sorguda tüm amenity türlerini çeker (hızlı mod).

Kullanım:
    python ingestion/osm/fetch_amenities.py
"""
import time
import logging
import requests
import pandas as pd
from sqlalchemy import text
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), "..", ".."))
from ingestion.utils.db import get_engine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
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

# amenity_type → (OSM tag key, OSM tag value)
AMENITY_TAGS = {
    "hospital":    ("amenity",  "hospital"),
    "school":      ("amenity",  "school"),
    "park":        ("leisure",  "park"),
    "pharmacy":    ("amenity",  "pharmacy"),
    "supermarket": ("shop",     "supermarket"),
    "bus_stop":    ("highway",  "bus_stop"),
}


def build_district_query(district: str) -> str:
    """Bir ilçe için tüm amenity türlerini tek sorguda çeker."""
    tag_lines = "\n      ".join(
        f'node["{key}"="{val}"](area.searchArea);\n      '
        f'way["{key}"="{val}"](area.searchArea);\n      '
        f'relation["{key}"="{val}"](area.searchArea);'
        for key, val in AMENITY_TAGS.values()
    )
    return f"""
    [out:json][timeout:60];
    area["name"="{district}"]["admin_level"="6"]["boundary"="administrative"]->.searchArea;
    (
      {tag_lines}
    );
    out tags;
    """


def classify_element(tags: dict) -> str | None:
    """Bir OSM elementinin amenity türünü döner."""
    for amenity_type, (key, val) in AMENITY_TAGS.items():
        if tags.get(key) == val:
            return amenity_type
    return None


def fetch_district(district: str) -> list[dict]:
    """Bir ilçenin tüm tesis verilerini çeker, sayıları döner."""
    query = build_district_query(district)
    fetched_at = datetime.now(timezone.utc)

    for mirror in OVERPASS_MIRRORS:
        try:
            response = requests.post(mirror, data={"data": query}, timeout=65)
            response.raise_for_status()
            elements = response.json().get("elements", [])

            # Amenity türlerine göre say
            counts: dict[str, int] = {k: 0 for k in AMENITY_TAGS}
            for el in elements:
                amenity_type = classify_element(el.get("tags", {}))
                if amenity_type:
                    counts[amenity_type] += 1

            records = [
                {
                    "district_name": district,
                    "city_name": "İstanbul",
                    "amenity_type": amenity_type,
                    "count": count,
                    "fetched_at": fetched_at,
                }
                for amenity_type, count in counts.items()
            ]
            logger.info(f"✓ {district} — {sum(counts.values())} tesis bulundu")
            return records

        except requests.exceptions.Timeout:
            logger.warning(f"Timeout — {mirror} / {district}, sonraki mirror...")
            time.sleep(2)
        except Exception as e:
            logger.error(f"Hata — {mirror} / {district}: {e}")
            time.sleep(2)

    logger.error(f"✗ {district} — tüm mirror'lar başarısız, atlandı.")
    return []


def fetch_all_amenities(max_workers: int = 4) -> pd.DataFrame:
    """Tüm ilçeleri paralel olarak çeker."""
    all_records: list[dict] = []
    total = len(ISTANBUL_DISTRICTS)
    done = 0

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(fetch_district, d): d for d in ISTANBUL_DISTRICTS}
        for future in as_completed(futures):
            done += 1
            district = futures[future]
            try:
                records = future.result()
                all_records.extend(records)
            except Exception as e:
                logger.error(f"Beklenmedik hata — {district}: {e}")
            logger.info(f"[{done}/{total}] tamamlandı")

    return pd.DataFrame(all_records)


def save_to_db(df: pd.DataFrame) -> None:
    """DataFrame'i raw.osm_amenities tablosuna kaydeder."""
    if df.empty:
        logger.warning("Kaydedilecek veri yok.")
        return

    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text("""
            DELETE FROM raw.osm_amenities
            WHERE fetched_at::date = CURRENT_DATE
        """))
        df.to_sql(
            name="osm_amenities",
            schema="raw",
            con=conn,
            if_exists="append",
            index=False
        )
        conn.execute(text("""
            INSERT INTO raw.data_source_log (source_name, table_name, rows_loaded, status)
            VALUES ('OpenStreetMap Overpass', 'raw.osm_amenities', :rows, 'success')
        """), {"rows": len(df)})

    logger.info(f"✓ {len(df)} satır raw.osm_amenities tablosuna yazıldı.")


def main() -> None:
    logger.info("OSM amenity ingestion başlıyor (paralel mod, 2 worker)...")
    df = fetch_all_amenities(max_workers=2)
    logger.info(f"Toplam {len(df)} kayıt çekildi.")
    save_to_db(df)
    logger.info("Tamamlandı.")


if __name__ == "__main__":
    main()

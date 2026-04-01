"""
OpenStreetMap Overpass API — Türkiye 81 il bazlı tesis sayıları.
İstanbul hariç (onun için ilçe bazlı veri var).
Hedef: raw.osm_province_amenities

Kullanım:
    python ingestion/osm/fetch_province_amenities.py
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

# İstanbul hariç 80 il (İstanbul için ilçe bazlı veri kullanıyoruz)
TURKEY_PROVINCES = [
    "Adana", "Adıyaman", "Afyonkarahisar", "Ağrı", "Amasya", "Ankara",
    "Antalya", "Artvin", "Aydın", "Balıkesir", "Bilecik", "Bingöl",
    "Bitlis", "Bolu", "Burdur", "Bursa", "Çanakkale", "Çankırı",
    "Çorum", "Denizli", "Diyarbakır", "Edirne", "Elazığ", "Erzincan",
    "Erzurum", "Eskişehir", "Gaziantep", "Giresun", "Gümüşhane", "Hakkari",
    "Hatay", "Isparta", "İçel", "İzmir", "Kars", "Kastamonu",
    "Kayseri", "Kırklareli", "Kırşehir", "Kocaeli", "Konya", "Kütahya",
    "Malatya", "Manisa", "Kahramanmaraş", "Mardin", "Muğla", "Muş",
    "Nevşehir", "Niğde", "Ordu", "Rize", "Sakarya", "Samsun",
    "Siirt", "Sinop", "Sivas", "Tekirdağ", "Tokat", "Trabzon",
    "Tunceli", "Şanlıurfa", "Uşak", "Van", "Yozgat", "Zonguldak",
    "Aksaray", "Bayburt", "Karaman", "Kırıkkale", "Batman", "Şırnak",
    "Bartın", "Ardahan", "Iğdır", "Yalova", "Karabük", "Kilis",
    "Osmaniye", "Düzce"
]

AMENITY_TAGS = {
    "hospital":    ("amenity",  "hospital"),
    "school":      ("amenity",  "school"),
    "park":        ("leisure",  "park"),
    "pharmacy":    ("amenity",  "pharmacy"),
    "supermarket": ("shop",     "supermarket"),
    "bus_stop":    ("highway",  "bus_stop"),
}


def build_query(province: str) -> str:
    tag_lines = "\n      ".join(
        f'node["{key}"="{val}"](area.searchArea);\n      '
        f'way["{key}"="{val}"](area.searchArea);\n      '
        f'relation["{key}"="{val}"](area.searchArea);'
        for key, val in AMENITY_TAGS.values()
    )
    return f"""
    [out:json][timeout:90];
    area["name"="{province}"]["admin_level"="4"]["boundary"="administrative"]->.searchArea;
    (
      {tag_lines}
    );
    out tags;
    """


def classify_element(tags: dict) -> str | None:
    for amenity_type, (key, val) in AMENITY_TAGS.items():
        if tags.get(key) == val:
            return amenity_type
    return None


def fetch_province(province: str) -> list[dict]:
    query = build_query(province)
    fetched_at = datetime.now(timezone.utc)

    for mirror in OVERPASS_MIRRORS:
        try:
            response = requests.post(mirror, data={"data": query}, timeout=95)
            response.raise_for_status()
            elements = response.json().get("elements", [])

            counts: dict[str, int] = {k: 0 for k in AMENITY_TAGS}
            for el in elements:
                amenity_type = classify_element(el.get("tags", {}))
                if amenity_type:
                    counts[amenity_type] += 1

            records = [
                {
                    "province_name": province,
                    "amenity_type": amenity_type,
                    "count": count,
                    "fetched_at": fetched_at,
                }
                for amenity_type, count in counts.items()
            ]
            logger.info(f"✓ {province} — {sum(counts.values())} tesis")
            return records

        except requests.exceptions.Timeout:
            logger.warning(f"Timeout — {mirror} / {province}, sonraki mirror...")
            time.sleep(3)
        except Exception as e:
            logger.error(f"Hata — {mirror} / {province}: {e}")
            time.sleep(3)

    logger.error(f"✗ {province} — tüm mirror'lar başarısız.")
    return []


def create_table() -> None:
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS raw.osm_province_amenities (
                id              SERIAL PRIMARY KEY,
                province_name   VARCHAR(100) NOT NULL,
                amenity_type    VARCHAR(50) NOT NULL,
                count           INTEGER NOT NULL DEFAULT 0,
                fetched_at      TIMESTAMP DEFAULT NOW()
            )
        """))
    logger.info("Tablo hazır: raw.osm_province_amenities")


def fetch_all(max_workers: int = 2) -> pd.DataFrame:
    all_records = []
    done = 0
    total = len(TURKEY_PROVINCES)

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(fetch_province, p): p for p in TURKEY_PROVINCES}
        for future in as_completed(futures):
            done += 1
            try:
                records = future.result()
                all_records.extend(records)
            except Exception as e:
                logger.error(f"Beklenmedik hata: {e}")
            logger.info(f"[{done}/{total}] tamamlandı")

    return pd.DataFrame(all_records)


def save_to_db(df: pd.DataFrame) -> None:
    if df.empty:
        logger.warning("Kaydedilecek veri yok.")
        return
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text("""
            DELETE FROM raw.osm_province_amenities
            WHERE fetched_at::date = CURRENT_DATE
        """))
        df.to_sql("osm_province_amenities", schema="raw", con=conn, if_exists="append", index=False)
        conn.execute(text("""
            INSERT INTO raw.data_source_log (source_name, table_name, rows_loaded, status)
            VALUES ('OSM Provinces', 'raw.osm_province_amenities', :rows, 'success')
        """), {"rows": len(df)})
    logger.info(f"✓ {len(df)} satır kaydedildi.")


def main() -> None:
    create_table()
    logger.info(f"80 il için OSM ingestion başlıyor (2 worker)...")
    df = fetch_all(max_workers=2)
    logger.info(f"Toplam {len(df)} kayıt çekildi.")
    save_to_db(df)
    if not df.empty:
        pivot = df.pivot_table(index="province_name", columns="amenity_type", values="count", aggfunc="sum")
        print(pivot.sort_values("hospital", ascending=False).head(10).to_string())


if __name__ == "__main__":
    main()

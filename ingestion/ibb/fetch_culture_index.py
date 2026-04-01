"""
İBB 34 Dakika İstanbul — Kültürel Aktivite İndeksi
Mahalle bazlı veriyi ilçe ortalamasına indirger.
Hedef: raw.ibb_culture_index

Kullanım:
    python ingestion/ibb/fetch_culture_index.py
"""
import logging
import requests
import pandas as pd
from sqlalchemy import text
from datetime import datetime, timezone

import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), "..", ".."))
from ingestion.utils.db import get_engine

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

URL = (
    "https://data.ibb.gov.tr/dataset/a86fd366-e913-4940-b168-4cccb48603fc"
    "/resource/60bb9c23-fef7-4099-bc18-3cfef1feff69/download/kulturel_aktivite_index.geojson"
)

# İBB verisinki büyük harf ilçe adlarını standart ada çevir
DISTRICT_NAME_MAP = {
    "ADALAR": "Adalar", "ARNAVUTKÖY": "Arnavutköy", "ATAŞEHİR": "Ataşehir",
    "AVCILAR": "Avcılar", "BAĞCILAR": "Bağcılar", "BAHÇELİEVLER": "Bahçelievler",
    "BAKIRKÖY": "Bakırköy", "BAŞAKŞEHİR": "Başakşehir", "BAYRAMPAŞA": "Bayrampaşa",
    "BEŞİKTAŞ": "Beşiktaş", "BEYKOZ": "Beykoz", "BEYLİKDÜZÜ": "Beylikdüzü",
    "BEYOĞLU": "Beyoğlu", "BÜYÜKÇEKMECE": "Büyükçekmece", "ÇATALCA": "Çatalca",
    "ÇEKMEKÖY": "Çekmeköy", "ESENLER": "Esenler", "ESENYURT": "Esenyurt",
    "EYÜPSULTAN": "Eyüpsultan", "FATİH": "Fatih", "GAZİOSMANPAŞA": "Gaziosmanpaşa",
    "GÜNGÖREN": "Güngören", "KADIKÖY": "Kadıköy", "KAĞITHANE": "Kağıthane",
    "KARTAL": "Kartal", "KÜÇÜKÇEKMECE": "Küçükçekmece", "MALTEPE": "Maltepe",
    "PENDİK": "Pendik", "SANCAKTEPE": "Sancaktepe", "SARIYER": "Sarıyer",
    "ŞİLE": "Şile", "SİLİVRİ": "Silivri", "ŞİŞLİ": "Şişli",
    "SULTANBEYLİ": "Sultanbeyli", "SULTANGAZİ": "Sultangazi", "TUZLA": "Tuzla",
    "ÜMRANİYE": "Ümraniye", "ÜSKÜDAR": "Üsküdar", "ZEYTİNBURNU": "Zeytinburnu",
}


def create_table() -> None:
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS raw.ibb_culture_index (
                id              SERIAL PRIMARY KEY,
                district_name   VARCHAR(100) NOT NULL,
                city_name       VARCHAR(100) NOT NULL DEFAULT 'İstanbul',
                culture_index   NUMERIC(10, 4),
                mahalle_count   INTEGER,
                fetched_at      TIMESTAMP DEFAULT NOW()
            )
        """))
    logger.info("Tablo hazır: raw.ibb_culture_index")


def fetch_and_transform() -> pd.DataFrame:
    logger.info("Kültürel aktivite indeksi indiriliyor...")
    r = requests.get(URL, timeout=20)
    r.raise_for_status()
    features = r.json().get("features", [])
    logger.info(f"{len(features)} mahalle kaydı çekildi.")

    rows = []
    for f in features:
        p = f["properties"]
        rows.append({
            "ilce_raw": p.get("ILCE_ADI", ""),
            "culture_index": p.get("KULTUREL_AKTIVITE_INDEX", 0),
        })

    df = pd.DataFrame(rows)
    df["district_name"] = df["ilce_raw"].map(DISTRICT_NAME_MAP)
    df = df[df["district_name"].notna()]

    # İlçe bazında ortalama
    result = (
        df.groupby("district_name")
        .agg(
            culture_index=("culture_index", "mean"),
            mahalle_count=("culture_index", "count"),
        )
        .reset_index()
    )
    result["culture_index"] = result["culture_index"].round(4)
    result["city_name"] = "İstanbul"
    result["fetched_at"] = datetime.now(timezone.utc)

    logger.info(f"{len(result)} ilçe agregasyonu tamamlandı.")
    return result


def save_to_db(df: pd.DataFrame) -> None:
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM raw.ibb_culture_index"))
        df.to_sql("ibb_culture_index", schema="raw", con=conn, if_exists="append", index=False)
        conn.execute(text("""
            INSERT INTO raw.data_source_log (source_name, table_name, rows_loaded, status)
            VALUES ('İBB 34 Dakika Kültür İndeksi', 'raw.ibb_culture_index', :rows, 'success')
        """), {"rows": len(df)})
    logger.info(f"✓ {len(df)} ilçe kaydedildi.")


def main() -> None:
    create_table()
    df = fetch_and_transform()
    save_to_db(df)
    print(df.sort_values("culture_index", ascending=False).to_string(index=False))


if __name__ == "__main__":
    main()

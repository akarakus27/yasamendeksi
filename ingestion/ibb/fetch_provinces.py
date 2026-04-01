"""
TÜİK 2023 — Türkiye 81 il nüfus ve alan verisi.
Kaynak: Statik CSV (ingestion/ibb/data/turkey_provinces_2023.csv)
Hedef : raw.turkey_provinces

Kullanım:
    python ingestion/ibb/fetch_provinces.py
"""
import logging
import pandas as pd
from pathlib import Path
from sqlalchemy import text
from datetime import datetime, timezone

import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), "..", ".."))
from ingestion.utils.db import get_engine

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

CSV_PATH = Path(__file__).parent / "data" / "turkey_provinces_2023.csv"


def create_table() -> None:
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS raw.turkey_provinces (
                id              SERIAL PRIMARY KEY,
                province_name   VARCHAR(100) NOT NULL,
                population      INTEGER NOT NULL,
                area_km2        NUMERIC(10,2) NOT NULL,
                pop_density     NUMERIC(10,2),
                year            INTEGER NOT NULL DEFAULT 2023,
                fetched_at      TIMESTAMP DEFAULT NOW()
            )
        """))
    logger.info("Tablo hazır: raw.turkey_provinces")


def load_and_transform() -> pd.DataFrame:
    df = pd.read_csv(CSV_PATH)
    df["pop_density"] = (df["population"] / df["area_km2"]).round(2)
    df["year"] = 2023
    df["fetched_at"] = datetime.now(timezone.utc)
    logger.info(f"{len(df)} il yüklendi.")
    return df


def save_to_db(df: pd.DataFrame) -> None:
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM raw.turkey_provinces WHERE year = 2023"))
        df.to_sql("turkey_provinces", schema="raw", con=conn, if_exists="append", index=False)
        conn.execute(text("""
            INSERT INTO raw.data_source_log (source_name, table_name, rows_loaded, status)
            VALUES ('TÜİK 2023 Statik CSV', 'raw.turkey_provinces', :rows, 'success')
        """), {"rows": len(df)})
    logger.info(f"✓ {len(df)} satır kaydedildi.")


def main() -> None:
    create_table()
    df = load_and_transform()
    save_to_db(df)
    print(df[["province_name", "population", "area_km2", "pop_density"]]
          .sort_values("population", ascending=False)
          .head(10).to_string(index=False))


if __name__ == "__main__":
    main()

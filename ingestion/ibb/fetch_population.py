"""
TÜİK 2023 — İstanbul ilçe nüfus ve alan verisi.
Kaynak: Statik CSV (ingestion/ibb/data/istanbul_population_2023.csv)
Hedef : raw.ibb_population

Kullanım:
    python ingestion/ibb/fetch_population.py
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

CSV_PATH = Path(__file__).parent / "data" / "istanbul_population_2023.csv"


def create_table() -> None:
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS raw.ibb_population (
                id              SERIAL PRIMARY KEY,
                district_name   VARCHAR(100) NOT NULL,
                city_name       VARCHAR(100) NOT NULL DEFAULT 'İstanbul',
                year            INTEGER NOT NULL,
                population      INTEGER NOT NULL,
                area_km2        NUMERIC(10,2),
                pop_density     NUMERIC(10,2),  -- kişi/km²
                fetched_at      TIMESTAMP DEFAULT NOW()
            )
        """))
    logger.info("Tablo hazır: raw.ibb_population")


def load_and_transform() -> pd.DataFrame:
    df = pd.read_csv(CSV_PATH)
    df["city_name"] = "İstanbul"
    df["year"] = 2023
    df["pop_density"] = (df["population"] / df["area_km2"]).round(2)
    df["fetched_at"] = datetime.now(timezone.utc)
    logger.info(f"{len(df)} ilçe yüklendi.")
    return df


def save_to_db(df: pd.DataFrame) -> None:
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM raw.ibb_population WHERE year = 2023"))
        df.to_sql("ibb_population", schema="raw", con=conn, if_exists="append", index=False)
        conn.execute(text("""
            INSERT INTO raw.data_source_log (source_name, table_name, rows_loaded, status)
            VALUES ('TÜİK 2023 Statik CSV', 'raw.ibb_population', :rows, 'success')
        """), {"rows": len(df)})
    logger.info(f"✓ {len(df)} satır raw.ibb_population tablosuna yazıldı.")


def main() -> None:
    create_table()
    df = load_and_transform()
    save_to_db(df)
    print(df[["district_name", "population", "area_km2", "pop_density"]]
          .sort_values("pop_density", ascending=False)
          .to_string(index=False))


if __name__ == "__main__":
    main()

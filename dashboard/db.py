"""Dashboard için veritabanı bağlantısı ve veri çekme fonksiyonları."""
import os
import pandas as pd
import streamlit as st
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()


@st.cache_resource
def get_engine():
    url = (
        f"postgresql+psycopg2://"
        f"{os.getenv('DB_USER', 'livability')}:"
        f"{os.getenv('DB_PASSWORD', 'livability2026')}@"
        f"{os.getenv('DB_HOST', 'localhost')}:"
        f"{os.getenv('DB_PORT', '5432')}/"
        f"{os.getenv('DB_NAME', 'livability')}"
    )
    return create_engine(url, pool_pre_ping=True)


@st.cache_data(ttl=3600)
def get_amenities_summary() -> pd.DataFrame:
    """İlçe bazlı tesis sayılarını pivot halde döner."""
    query = """
        SELECT
            district_name,
            city_name,
            amenity_type,
            count
        FROM staging.stg_osm__amenities
        ORDER BY district_name, amenity_type
    """
    engine = get_engine()
    with engine.connect() as conn:
        df = pd.read_sql(text(query), conn)

    # Pivot: her satır bir ilçe, her kolon bir tesis türü
    pivot = df.pivot_table(
        index=["district_name", "city_name"],
        columns="amenity_type",
        values="count",
        aggfunc="sum",
        fill_value=0
    ).reset_index()
    pivot.columns.name = None
    return pivot


@st.cache_data(ttl=3600)
def get_district_list() -> list[str]:
    """İlçe listesini döner."""
    df = get_amenities_summary()
    return sorted(df["district_name"].tolist())

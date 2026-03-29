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
def get_livability_scores() -> pd.DataFrame:
    """mart_livability_scores tablosundan tüm ilçe skorlarını döner."""
    query = """
        SELECT
            district_name,
            city_name,
            hospital_count,
            pharmacy_count,
            school_count,
            park_count,
            supermarket_count,
            bus_stop_count,
            health_score,
            education_score,
            infrastructure_score,
            livability_score
        FROM analytics.mart_livability_scores
        ORDER BY livability_score DESC
    """
    engine = get_engine()
    with engine.connect() as conn:
        return pd.read_sql(text(query), conn)


@st.cache_data(ttl=3600)
def get_amenities_summary() -> pd.DataFrame:
    """Geriye dönük uyumluluk için livability scores döner."""
    return get_livability_scores()


@st.cache_data(ttl=3600)
def get_district_list() -> list[str]:
    """İlçe listesini döner."""
    df = get_livability_scores()
    return sorted(df["district_name"].tolist())

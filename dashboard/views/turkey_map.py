"""Türkiye İl Haritası sayfası — choropleth."""
import json
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from pathlib import Path
import sys, os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from db import get_engine
from style import render_insight

GEOJSON_PATH = Path(__file__).parent.parent / "data" / "turkey_provinces.geojson"


@st.cache_data(ttl=3600)
def load_geojson():
    with open(GEOJSON_PATH, encoding="utf-8") as f:
        return json.load(f)


@st.cache_data(ttl=3600)
def get_province_scores() -> pd.DataFrame:
    from sqlalchemy import text
    engine = get_engine()
    query = """
        SELECT
            province_name,
            population,
            health_score,
            education_score,
            infrastructure_score,
            crowding_score,
            livability_score
        FROM analytics.mart_province_scores
        ORDER BY livability_score DESC NULLS LAST
    """
    try:
        with engine.connect() as conn:
            return pd.read_sql(text(query), conn)
    except Exception:
        return pd.DataFrame()


def render():
    st.title("🗺️ Türkiye Yaşanabilirlik Haritası")
    st.caption("81 il • Veriler: OpenStreetMap + TÜİK 2023 • İstanbul: ilçe ortalaması")

    geojson = load_geojson()
    df = get_province_scores()

    if df.empty:
        st.warning("İl verileri henüz hazır değil. OSM il ingestion scriptini çalıştırın.")
        st.code("python ingestion/osm/fetch_province_amenities.py")
        return

    # --- Metrik kartları ---
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("İl Sayısı", len(df))
    best = df.dropna(subset=["livability_score"]).iloc[0]
    worst = df.dropna(subset=["livability_score"]).iloc[-1]
    col2.metric("En Yüksek", f"{best['livability_score']}", best["province_name"])
    col3.metric("En Düşük", f"{worst['livability_score']}", worst["province_name"])
    col4.metric("Ortalama", f"{df['livability_score'].mean():.1f}")

    st.divider()

    # --- Choropleth harita ---
    st.subheader("Yaşanabilirlik Haritası")

    fig = px.choropleth(
        df,
        geojson=geojson,
        locations="province_name",
        featureidkey="properties.province_name",
        color="livability_score",
        color_continuous_scale=["#d73027", "#fee08b", "#1a9850"],
        range_color=[0, 100],
        labels={"livability_score": "Skor"},
        hover_name="province_name",
        hover_data={
            "livability_score": True,
            "health_score": True,
            "education_score": True,
            "infrastructure_score": True,
            "crowding_score": True,
            "population": ":,"
        },
    )
    fig.update_geos(
        fitbounds="locations",
        visible=False,
        bgcolor="rgba(0,0,0,0)",
    )
    fig.update_layout(
        height=550,
        margin={"r": 0, "t": 0, "l": 0, "b": 0},
        paper_bgcolor="rgba(0,0,0,0)",
        coloraxis_colorbar={"title": "Skor", "thickness": 15},
    )
    st.plotly_chart(fig, use_container_width=True)

    # Insight
    top5 = df.dropna(subset=["livability_score"]).head(5)
    bottom5 = df.dropna(subset=["livability_score"]).tail(5)
    ci1, ci2 = st.columns(2)
    with ci1:
        names = ", ".join(top5["province_name"].tolist())
        render_insight("En Yaşanabilir İller", f"{names} — batı ve kıyı illeri sağlık ve eğitim altyapısıyla öne çıkıyor.")
    with ci2:
        names = ", ".join(bottom5["province_name"].tolist())
        render_insight("Gelişime Açık İller", f"{names} — doğu illerinde tesis yoğunluğu düşük.", warn=True)

    st.divider()

    # --- Bar chart ---
    st.subheader("İl Sıralaması")
    df_sorted = df.dropna(subset=["livability_score"]).sort_values("livability_score", ascending=True)

    fig2 = px.bar(
        df_sorted,
        x="livability_score",
        y="province_name",
        orientation="h",
        color="livability_score",
        color_continuous_scale=["#d73027", "#fee08b", "#1a9850"],
        range_color=[0, 100],
        labels={"livability_score": "Skor (0-100)", "province_name": "İl"},
        height=1800,
    )
    fig2.update_layout(
        coloraxis_showscale=False,
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        yaxis={"tickfont": {"size": 10}},
    )
    st.plotly_chart(fig2, use_container_width=True)

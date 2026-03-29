"""Ana Harita sayfası — ilçe bazlı tesis yoğunluğu."""
import streamlit as st
import plotly.express as px
import pandas as pd
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from db import get_amenities_summary


def compute_scores(df: pd.DataFrame) -> pd.DataFrame:
    """Her ilçe için 0-100 arası basit skor hesaplar (min-max normalizasyon)."""
    cols = ["hospital", "school", "park", "pharmacy", "supermarket", "bus_stop"]
    available = [c for c in cols if c in df.columns]

    scored = df.copy()
    for col in available:
        mn, mx = scored[col].min(), scored[col].max()
        if mx > mn:
            scored[f"{col}_score"] = (scored[col] - mn) / (mx - mn) * 100
        else:
            scored[f"{col}_score"] = 50.0

    score_cols = [f"{c}_score" for c in available]
    scored["total_score"] = scored[score_cols].mean(axis=1).round(1)
    return scored


def render():
    st.title("🏠 İstanbul İlçe Yaşanabilirlik Haritası")
    st.caption("Veriler: OpenStreetMap • Skor: tesis yoğunluğuna göre min-max normalizasyon")

    with st.spinner("Veriler yükleniyor..."):
        try:
            df = get_amenities_summary()
        except Exception as e:
            st.error(f"Veritabanı bağlantı hatası: {e}")
            return

    if df.empty:
        st.warning("Henüz veri yok. OSM ingestion scriptini çalıştırın.")
        return

    df = compute_scores(df)

    # --- Metrik kartları ---
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("İlçe Sayısı", len(df))
    col2.metric("En Yüksek Skor", f"{df['total_score'].max():.1f}", df.loc[df['total_score'].idxmax(), 'district_name'])
    col3.metric("En Düşük Skor", f"{df['total_score'].min():.1f}", df.loc[df['total_score'].idxmin(), 'district_name'])
    col4.metric("Ortalama Skor", f"{df['total_score'].mean():.1f}")

    st.divider()

    # --- Bar chart ---
    st.subheader("İlçe Skorları")

    df_sorted = df.sort_values("total_score", ascending=True)

    fig = px.bar(
        df_sorted,
        x="total_score",
        y="district_name",
        orientation="h",
        color="total_score",
        color_continuous_scale=["#d73027", "#fee08b", "#1a9850"],
        range_color=[0, 100],
        labels={"total_score": "Skor (0-100)", "district_name": "İlçe"},
        height=700,
    )
    fig.update_layout(
        coloraxis_showscale=False,
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        yaxis={"tickfont": {"size": 11}},
    )
    st.plotly_chart(fig, use_container_width=True)

    st.divider()

    # --- Ham veri tablosu ---
    with st.expander("Ham veriyi gör"):
        display_cols = ["district_name", "city_name"] + [
            c for c in ["hospital", "school", "park", "pharmacy", "supermarket", "bus_stop"]
            if c in df.columns
        ] + ["total_score"]
        st.dataframe(df[display_cols].sort_values("total_score", ascending=False), use_container_width=True)

"""Metrik Detay sayfası — tesis türüne göre ilçe sıralaması."""
import streamlit as st
import plotly.express as px
import sys, os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from db import get_amenities_summary

AMENITY_LABELS = {
    "hospital": "🏥 Hastane",
    "school": "🏫 Okul",
    "park": "🌳 Park",
    "pharmacy": "💊 Eczane",
    "supermarket": "🛒 Market",
    "bus_stop": "🚌 Otobüs Durağı",
}


def render():
    st.title("📊 Metrik Detay")
    st.caption("Tesis türüne göre ilçe sıralaması")

    try:
        df = get_amenities_summary()
    except Exception as e:
        st.error(f"Veritabanı bağlantı hatası: {e}")
        return

    if df.empty:
        st.warning("Henüz veri yok.")
        return

    amenity_cols = {k: v for k, v in AMENITY_LABELS.items() if k in df.columns}

    selected_amenity = st.selectbox(
        "Tesis türü seç",
        options=list(amenity_cols.keys()),
        format_func=lambda x: amenity_cols[x]
    )

    df_sorted = df[["district_name", selected_amenity]].sort_values(selected_amenity, ascending=False)

    # Top / Bottom filtresi
    show = st.radio("Göster", ["Tümü", "İlk 10", "Son 10"], horizontal=True)
    if show == "İlk 10":
        df_sorted = df_sorted.head(10)
    elif show == "Son 10":
        df_sorted = df_sorted.tail(10).sort_values(selected_amenity, ascending=False)

    fig = px.bar(
        df_sorted,
        x="district_name",
        y=selected_amenity,
        color=selected_amenity,
        color_continuous_scale=["#d73027", "#fee08b", "#1a9850"],
        labels={"district_name": "İlçe", selected_amenity: amenity_cols[selected_amenity]},
        height=450,
    )
    fig.update_layout(
        coloraxis_showscale=False,
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        xaxis={"tickangle": -45},
    )
    st.plotly_chart(fig, use_container_width=True)

    # İstatistik
    col1, col2, col3 = st.columns(3)
    col1.metric("Toplam", int(df[selected_amenity].sum()))
    col2.metric("Ortalama / İlçe", f"{df[selected_amenity].mean():.1f}")
    col3.metric("Maks", f"{df[selected_amenity].max():.0f} ({df.loc[df[selected_amenity].idxmax(), 'district_name']})")

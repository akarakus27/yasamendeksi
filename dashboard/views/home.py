"""Ana Harita sayfası — ilçe bazlı yaşanabilirlik skoru."""
import streamlit as st
import plotly.express as px
import sys, os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from db import get_livability_scores


def render():
    st.title("🏠 İstanbul İlçe Yaşanabilirlik Haritası")
    st.caption("Veriler: OpenStreetMap • Metodoloji: sağlık %33 + eğitim %33 + altyapı %33")

    with st.spinner("Veriler yükleniyor..."):
        try:
            df = get_livability_scores()
        except Exception as e:
            st.error(f"Veritabanı bağlantı hatası: {e}")
            return

    if df.empty:
        st.warning("Henüz veri yok. OSM ingestion scriptini çalıştırın.")
        return

    # --- Metrik kartları ---
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("İlçe Sayısı", len(df))
    best = df.iloc[0]
    worst = df.iloc[-1]
    col2.metric("En Yüksek", f"{best['livability_score']}", best['district_name'])
    col3.metric("En Düşük", f"{worst['livability_score']}", worst['district_name'])
    col4.metric("Ortalama", f"{df['livability_score'].mean():.1f}")

    st.divider()

    # --- Bar chart ---
    st.subheader("İlçe Yaşanabilirlik Skorları")

    df_sorted = df.sort_values("livability_score", ascending=True)

    fig = px.bar(
        df_sorted,
        x="livability_score",
        y="district_name",
        orientation="h",
        color="livability_score",
        color_continuous_scale=["#d73027", "#fee08b", "#1a9850"],
        range_color=[0, 100],
        labels={"livability_score": "Skor (0-100)", "district_name": "İlçe"},
        height=700,
        hover_data={
            "health_score": True,
            "education_score": True,
            "infrastructure_score": True,
        }
    )
    fig.update_layout(
        coloraxis_showscale=False,
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        yaxis={"tickfont": {"size": 11}},
    )
    st.plotly_chart(fig, use_container_width=True)

    st.divider()

    # --- Boyut skorları karşılaştırması ---
    st.subheader("Boyut Skorları")
    fig2 = px.bar(
        df_sorted,
        x="district_name",
        y=["health_score", "education_score", "infrastructure_score"],
        barmode="group",
        color_discrete_map={
            "health_score": "#e74c3c",
            "education_score": "#3498db",
            "infrastructure_score": "#2ecc71",
        },
        labels={
            "district_name": "İlçe",
            "value": "Skor",
            "variable": "Boyut"
        },
        height=400,
    )
    fig2.update_layout(
        xaxis={"tickangle": -45},
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
    )
    newnames = {
        "health_score": "Sağlık",
        "education_score": "Eğitim",
        "infrastructure_score": "Altyapı"
    }
    fig2.for_each_trace(lambda t: t.update(name=newnames.get(t.name, t.name)))
    st.plotly_chart(fig2, use_container_width=True)

    # --- Tablo ---
    with st.expander("Tüm veriyi gör"):
        st.dataframe(
            df[["district_name", "hospital_count", "pharmacy_count", "school_count",
                "park_count", "supermarket_count", "bus_stop_count",
                "health_score", "education_score", "infrastructure_score", "livability_score"]
            ].rename(columns={
                "district_name": "İlçe",
                "hospital_count": "Hastane",
                "pharmacy_count": "Eczane",
                "school_count": "Okul",
                "park_count": "Park",
                "supermarket_count": "Market",
                "bus_stop_count": "Otobüs Durağı",
                "health_score": "Sağlık Skoru",
                "education_score": "Eğitim Skoru",
                "infrastructure_score": "Altyapı Skoru",
                "livability_score": "Toplam Skor",
            }),
            use_container_width=True,
            hide_index=True,
        )

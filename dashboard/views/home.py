"""Ana Harita sayfası — ilçe bazlı yaşanabilirlik skoru."""
import streamlit as st
import plotly.express as px
import pandas as pd
import sys, os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from db import get_livability_scores
from style import render_insight
from views.museums import get_ibb_place_directory, get_ibb_cultural_events


def render():
    st.title("🏙️ İstanbul İlçe Yaşanabilirlik Analizi")
    st.caption("Sağlık %25 · Eğitim %20 · Altyapı %20 · Kalabalık %15 · Kültür %10 · Trafik %10")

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

    try:
        ibb_places = get_ibb_place_directory()
        ibb_events = get_ibb_cultural_events()
    except Exception:
        ibb_places = pd.DataFrame()
        ibb_events = pd.DataFrame()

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
            "traffic_score": True,
        }
    )
    fig.update_layout(
        coloraxis_showscale=False,
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        yaxis={"tickfont": {"size": 11}},
    )
    st.plotly_chart(fig, use_container_width=True)

    # Otomatik insight
    top = df_sorted.iloc[-1]  # en yüksek
    bottom = df_sorted.iloc[0]  # en düşük
    col_ins1, col_ins2 = st.columns(2)
    with col_ins1:
        render_insight(
            f"En Yaşanabilir: {top['district_name']}",
            f"Sağlık ({top.get('health_score', 0):.0f}) ve eğitim ({top.get('education_score', 0):.0f}) "
            f"skorları öne çıkıyor. Toplam skor: {top['livability_score']:.1f}"
        )
    with col_ins2:
        render_insight(
            f"Gelişime Açık: {bottom['district_name']}",
            f"Toplam skor {bottom['livability_score']:.1f}. "
            f"Sağlık altyapısı ({bottom.get('health_score', 0):.0f}) ve "
            f"eğitim ({bottom.get('education_score', 0):.0f}) alanında yatırım gerekiyor.",
            warn=True,
        )

    st.divider()

    # --- Boyut skorları karşılaştırması ---
    st.subheader("Boyut Skorları")
    fig2 = px.bar(
        df_sorted,
        x="district_name",
        y=["health_score", "education_score", "infrastructure_score", "traffic_score"],
        barmode="group",
        color_discrete_map={
            "health_score": "#e74c3c",
            "education_score": "#3498db",
            "infrastructure_score": "#2ecc71",
            "traffic_score": "#f39c12",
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
        "infrastructure_score": "Altyapı",
        "traffic_score": "Trafik",
    }
    fig2.for_each_trace(lambda t: t.update(name=newnames.get(t.name, t.name)))
    st.plotly_chart(fig2, use_container_width=True)

    if not ibb_places.empty:
        st.divider()
        st.subheader("IBB Kultur Katmani")
        culture_view = df[["district_name", "culture_score"]].copy()
        official_counts = (
            ibb_places[ibb_places["district_name"] != ""]
            .groupby("district_name")
            .size()
            .reset_index(name="ibb_place_count")
        )
        merged = culture_view.merge(official_counts, on="district_name", how="left").fillna({"ibb_place_count": 0})
        merged["ibb_place_count"] = merged["ibb_place_count"].astype(int)

        c1, c2 = st.columns(2)
        with c1:
            fig3 = px.bar(
                merged.sort_values("culture_score").tail(10),
                x="culture_score",
                y="district_name",
                orientation="h",
                color="culture_score",
                color_continuous_scale=["#fde68a", "#f59e0b", "#b45309"],
                labels={"culture_score": "Kultur skoru", "district_name": "Ilce"},
                height=420,
            )
            fig3.update_layout(coloraxis_showscale=False, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig3, use_container_width=True)
        with c2:
            fig4 = px.bar(
                merged.sort_values("ibb_place_count").tail(10),
                x="ibb_place_count",
                y="district_name",
                orientation="h",
                color="ibb_place_count",
                color_continuous_scale=["#dbeafe", "#60a5fa", "#1d4ed8"],
                labels={"ibb_place_count": "IBB kurum sayisi", "district_name": "Ilce"},
                height=420,
            )
            fig4.update_layout(coloraxis_showscale=False, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig4, use_container_width=True)

        if not ibb_events.empty:
            latest_year = int(ibb_events["year"].max())
            latest_total = int(ibb_events[ibb_events["year"] == latest_year]["count"].sum())
            render_insight(
                "IBB Resmi Kultur Verisi",
                f"IBB kaynaklarina gore {latest_year} yilinda toplam {latest_total:,} kultur etkınligi kaydi var. "
                f"Ayni ekranda resmi kurum dagilimi ile kultur skorunu birlikte okuyabiliyoruz."
            )

    # Boyut açıklaması
    render_insight(
        "Boyut Skorları Nasıl Hesaplanıyor?",
        "Her boyut 0-100 arası min-max normalizasyonla hesaplanır. "
        "Sağlık: hastane + eczane yoğunluğu | Eğitim: okul yoğunluğu | "
        "Altyapı: park + market + ulaşım | Trafik: yol + sinyal yoğunluğu (ters — az trafik = yüksek skor)"
    )

    # --- Tablo ---
    with st.expander("Tüm veriyi gör"):
        st.dataframe(
            df[["district_name", "hospital_count", "pharmacy_count", "school_count",
                "park_count", "supermarket_count", "bus_stop_count",
                "health_score", "education_score", "infrastructure_score",
                "traffic_score", "livability_score"]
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
                "traffic_score": "Trafik Skoru",
                "livability_score": "Toplam Skor",
            }),
            use_container_width=True,
            hide_index=True,
        )

"""İlçe Karşılaştır sayfası."""
import streamlit as st
import plotly.graph_objects as go
import sys, os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from db import get_livability_scores, get_district_list

SCORE_LABELS = {
    "health_score": "Sağlık",
    "education_score": "Eğitim",
    "infrastructure_score": "Altyapı",
}

COUNT_LABELS = {
    "hospital_count": "Hastane",
    "pharmacy_count": "Eczane",
    "school_count": "Okul",
    "park_count": "Park",
    "supermarket_count": "Market",
    "bus_stop_count": "Otobüs Durağı",
}


def render():
    st.title("⚖️ İlçe Karşılaştır")
    st.caption("En fazla 3 ilçeyi yan yana karşılaştır")

    try:
        districts = get_district_list()
        df = get_livability_scores()
    except Exception as e:
        st.error(f"Veritabanı bağlantı hatası: {e}")
        return

    if not districts:
        st.warning("Henüz veri yok.")
        return

    col1, col2, col3 = st.columns(3)
    with col1:
        d1 = st.selectbox("1. İlçe", districts, index=districts.index("Fatih") if "Fatih" in districts else 0)
    with col2:
        d2 = st.selectbox("2. İlçe", districts, index=districts.index("Kadıköy") if "Kadıköy" in districts else 1)
    with col3:
        d3 = st.selectbox("3. İlçe (opsiyonel)", ["—"] + districts)

    selected = [d1, d2] + ([d3] if d3 != "—" else [])
    filtered = df[df["district_name"].isin(selected)].set_index("district_name")

    # --- Toplam skor kartları ---
    st.divider()
    cols = st.columns(len(selected))
    colors = ["#2196F3", "#FF5722", "#4CAF50"]
    for i, district in enumerate(selected):
        if district in filtered.index:
            score = filtered.loc[district, "livability_score"]
            cols[i].metric(district, f"{score} / 100")

    st.divider()

    # --- Radar chart ---
    st.subheader("Boyut Karşılaştırması")
    fig = go.Figure()
    score_cols = list(SCORE_LABELS.keys())
    labels = list(SCORE_LABELS.values())

    for i, district in enumerate(selected):
        if district not in filtered.index:
            continue
        values = [filtered.loc[district, c] for c in score_cols]
        values.append(values[0])

        fig.add_trace(go.Scatterpolar(
            r=values,
            theta=labels + [labels[0]],
            fill="toself",
            name=district,
            line_color=colors[i % len(colors)],
            opacity=0.7,
        ))

    fig.update_layout(
        polar={"radialaxis": {"visible": True, "range": [0, 100]}},
        height=450,
        paper_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig, use_container_width=True)

    # --- Tesis sayısı tablosu ---
    st.subheader("Tesis Sayıları")
    count_cols = list(COUNT_LABELS.keys())
    available = [c for c in count_cols if c in filtered.columns]
    display = filtered[available].rename(columns=COUNT_LABELS)
    st.dataframe(display.loc[[d for d in selected if d in filtered.index]].T, use_container_width=True)

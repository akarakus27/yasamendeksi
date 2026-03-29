"""İlçe Karşılaştır sayfası."""
import streamlit as st
import plotly.graph_objects as go
import sys, os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from db import get_amenities_summary, get_district_list

AMENITY_LABELS = {
    "hospital": "Hastane",
    "school": "Okul",
    "park": "Park",
    "pharmacy": "Eczane",
    "supermarket": "Market",
    "bus_stop": "Otobüs Durağı",
}


def render():
    st.title("⚖️ İlçe Karşılaştır")
    st.caption("En fazla 3 ilçeyi yan yana karşılaştır")

    try:
        districts = get_district_list()
        df = get_amenities_summary()
    except Exception as e:
        st.error(f"Veritabanı bağlantı hatası: {e}")
        return

    if not districts:
        st.warning("Henüz veri yok.")
        return

    col1, col2, col3 = st.columns(3)
    with col1:
        d1 = st.selectbox("1. İlçe", districts, index=0)
    with col2:
        d2 = st.selectbox("2. İlçe", districts, index=min(1, len(districts)-1))
    with col3:
        d3 = st.selectbox("3. İlçe (opsiyonel)", ["—"] + districts)

    selected = [d1, d2] + ([d3] if d3 != "—" else [])
    filtered = df[df["district_name"].isin(selected)]

    amenity_cols = [c for c in AMENITY_LABELS.keys() if c in df.columns]

    # --- Radar chart ---
    st.subheader("Radar Karşılaştırma")
    fig = go.Figure()
    colors = ["#2196F3", "#FF5722", "#4CAF50"]

    for i, (_, row) in enumerate(filtered.iterrows()):
        values = [row.get(c, 0) for c in amenity_cols]
        values.append(values[0])  # Kapatma noktası
        labels = [AMENITY_LABELS[c] for c in amenity_cols] + [AMENITY_LABELS[amenity_cols[0]]]

        fig.add_trace(go.Scatterpolar(
            r=values,
            theta=labels,
            fill="toself",
            name=row["district_name"],
            line_color=colors[i % len(colors)],
            opacity=0.7,
        ))

    fig.update_layout(
        polar={"radialaxis": {"visible": True}},
        height=500,
        paper_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig, use_container_width=True)

    # --- Tablo karşılaştırma ---
    st.subheader("Sayısal Karşılaştırma")
    display = filtered.set_index("district_name")[amenity_cols].rename(columns=AMENITY_LABELS)
    st.dataframe(display.T, use_container_width=True)

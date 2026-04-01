"""Metrik Detay sayfası — tesis türüne göre ilçe sıralaması."""
import streamlit as st
import plotly.express as px
import pandas as pd
import sys, os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from db import get_livability_scores
from style import render_insight
from views.museums import get_ibb_place_directory, get_ibb_theater_stats

AMENITY_COLS = {
    "hospital_count":    "🏥 Hastane",
    "pharmacy_count":    "💊 Eczane",
    "school_count":      "🏫 Okul",
    "park_count":        "🌳 Park",
    "supermarket_count": "🛒 Market",
    "bus_stop_count":    "🚌 Otobüs Durağı",
}

SCORE_COLS = {
    "health_score":         "❤️ Sağlık Skoru",
    "education_score":      "📚 Eğitim Skoru",
    "infrastructure_score": "🏗️ Altyapı Skoru",
    "crowding_score":       "👥 Kalabalık Skoru",
    "traffic_score":        "🚗 Trafik Skoru",
    "culture_score":        "🎭 Kültür Skoru",
    "livability_score":     "🏠 Toplam Skor",
}


def render():
    st.title("📊 Metrik Detay")
    st.caption("Tesis sayısı ve boyut skorlarına göre ilçe sıralaması")

    try:
        df = get_livability_scores()
        ibb_places = get_ibb_place_directory()
        ibb_theater = get_ibb_theater_stats()
    except Exception as e:
        st.error(f"Veritabanı bağlantı hatası: {e}")
        return

    if df.empty:
        st.warning("Henüz veri yok.")
        return

    # Mod seçimi: Tesis Sayısı vs Boyut Skoru
    mode = st.radio("Gösterim", ["Tesis Sayıları", "Boyut Skorları"], horizontal=True)

    if mode == "Tesis Sayıları":
        available = {k: v for k, v in AMENITY_COLS.items() if k in df.columns}
        selected = st.selectbox("Tesis türü", list(available.keys()), format_func=lambda x: available[x])
    else:
        available = {k: v for k, v in SCORE_COLS.items() if k in df.columns}
        selected = st.selectbox("Boyut", list(available.keys()), format_func=lambda x: available[x])

    # Top / Bottom filtresi
    show = st.radio("Göster", ["Tümü", "İlk 10", "Son 10"], horizontal=True)

    df_sorted = df[["district_name", selected]].dropna().sort_values(selected, ascending=False)
    if show == "İlk 10":
        df_sorted = df_sorted.head(10)
    elif show == "Son 10":
        df_sorted = df_sorted.tail(10).sort_values(selected, ascending=False)

    label = available.get(selected, selected)
    fig = px.bar(
        df_sorted.sort_values(selected),
        x=selected,
        y="district_name",
        orientation="h",
        color=selected,
        color_continuous_scale=["#d73027", "#fee08b", "#1a9850"],
        labels={"district_name": "İlçe", selected: label},
        height=max(350, len(df_sorted) * 28),
    )
    fig.update_layout(
        coloraxis_showscale=False,
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        yaxis={"tickfont": {"size": 11}},
    )
    st.plotly_chart(fig, use_container_width=True)

    # İstatistikler
    col1, col2, col3, col4 = st.columns(4)
    vals = df[selected].dropna()
    col1.metric("Toplam", f"{vals.sum():,.0f}" if mode == "Tesis Sayıları" else f"{vals.mean():.1f}")
    col2.metric("Ortalama", f"{vals.mean():.1f}")
    col3.metric("En Yüksek", f"{vals.max():.0f} ({df.loc[vals.idxmax(), 'district_name']})")
    col4.metric("En Düşük", f"{vals.min():.0f} ({df.loc[vals.idxmin(), 'district_name']})")

    # Insight
    top_name = df.loc[vals.idxmax(), "district_name"]
    bottom_name = df.loc[vals.idxmin(), "district_name"]
    ratio = vals.max() / vals.min() if vals.min() > 0 else 0

    if ratio > 5:
        render_insight(
            "Büyük Eşitsizlik",
            f"{top_name} ile {bottom_name} arasında {ratio:.0f}x fark var. "
            f"Bu metrikte ilçeler arası dağılım çok dengesiz.",
            warn=True,
        )
    else:
        render_insight(
            "Dağılım",
            f"{top_name} en yüksek ({vals.max():.0f}), "
            f"{bottom_name} en düşük ({vals.min():.0f}). "
            f"İlçeler arası fark {ratio:.1f}x."
        )

    if selected == "culture_score" and not ibb_places.empty:
        st.divider()
        st.subheader("IBB Resmi Kultur Karsilastirmasi")
        official_counts = (
            ibb_places[ibb_places["district_name"] != ""]
            .groupby(["district_name", "source"])
            .size()
            .reset_index(name="count")
        )
        pivot = official_counts.pivot(index="district_name", columns="source", values="count").fillna(0).reset_index()
        merged = df[["district_name", "culture_score"]].merge(pivot, on="district_name", how="left").fillna(0)

        fig2 = px.scatter(
            merged,
            x="culture_score",
            y="district_name",
            size=merged.drop(columns=["district_name", "culture_score"]).sum(axis=1),
            color=merged.drop(columns=["district_name", "culture_score"]).sum(axis=1),
            color_continuous_scale=["#dbeafe", "#60a5fa", "#1d4ed8"],
            labels={"x": "Kultur skoru", "y": "Ilce", "color": "IBB kurum sayisi"},
            height=max(350, len(merged) * 20),
        )
        fig2.update_layout(coloraxis_showscale=False, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig2, use_container_width=True)

        if not ibb_theater.empty and "audience" in ibb_theater.columns:
            top_stage = (
                ibb_theater.groupby("stage_name", as_index=False)["audience"]
                .sum()
                .sort_values("audience", ascending=False)
                .head(1)
            )
            if not top_stage.empty:
                render_insight(
                    "Resmi Veri Eslestirmesi",
                    f"Kultur skoru ile birlikte IBB kurum yogunlugunu da gosteriyoruz. "
                    f"Tiyatro tarafinda en yuksek seyirciyi alan sahne: {top_stage.iloc[0]['stage_name']}."
                )

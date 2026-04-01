"""Landing page — Hero, öne çıkan istatistikler, Senin İçin En İyi İlçe."""
import streamlit as st
import plotly.graph_objects as go
import sys, os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from db import get_livability_scores, get_engine
from style import render_hero, render_insight, render_score_card, score_color_hex

import pandas as pd
from sqlalchemy import text
from views.museums import get_ibb_place_directory, get_ibb_cultural_events, get_ibb_theater_stats


@st.cache_data(ttl=3600)
def get_province_scores() -> pd.DataFrame:
    engine = get_engine()
    query = "SELECT province_name, livability_score FROM analytics.mart_province_scores ORDER BY livability_score DESC NULLS LAST"
    with engine.connect() as conn:
        return pd.read_sql(text(query), conn)


def render():
    # ── HERO ──
    render_hero(
        "Türkiye Yaşanabilirlik Endeksi",
        "81 il, 39 ilçe, 6 boyut, 15.000+ veri noktası — hangi şehir/ilçe senin için en uygun?"
    )

    df = get_livability_scores()
    province_df = get_province_scores()
    try:
        ibb_places = get_ibb_place_directory()
        ibb_events = get_ibb_cultural_events()
        ibb_theater = get_ibb_theater_stats()
    except Exception:
        ibb_places = pd.DataFrame()
        ibb_events = pd.DataFrame()
        ibb_theater = pd.DataFrame()

    if df.empty:
        st.warning("Veri henüz yüklenmedi.")
        return

    # ── ÖNE ÇIKAN SAYILAR ──
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        render_score_card("81 İl", province_df["livability_score"].mean(), "Ort. yaşanabilirlik")
    with c2:
        best_prov = province_df.iloc[0]
        render_score_card(best_prov["province_name"], best_prov["livability_score"], "En yüksek il")
    with c3:
        render_score_card(f"{len(df)} İlçe", df["livability_score"].mean(), "İstanbul ortalaması")
    with c4:
        best = df.iloc[0]
        render_score_card(best["district_name"], best["livability_score"], "En iyi ilçe")
    with c5:
        worst = df.iloc[-1]
        render_score_card(worst["district_name"], worst["livability_score"], "En düşük ilçe")

    st.divider()

    if not ibb_places.empty or not ibb_events.empty or not ibb_theater.empty:
        st.markdown("### IBB Kultur Ozeti")
        kc1, kc2, kc3, kc4 = st.columns(4)
        kc1.metric("IBB Kutuphane", int((ibb_places["source"] == "Kutuphane").sum()) if not ibb_places.empty else 0)
        kc2.metric("IBB Muzesi", int((ibb_places["source"] == "IBB Muzesi").sum()) if not ibb_places.empty else 0)
        kc3.metric("Kultur Merkezi", int((ibb_places["source"] == "Kultur Merkezi").sum()) if not ibb_places.empty else 0)
        if not ibb_events.empty:
            latest_year = int(ibb_events["year"].max())
            latest_total = int(ibb_events[ibb_events["year"] == latest_year]["count"].sum())
            kc4.metric(f"{latest_year} Etkinlik", f"{latest_total:,}")
        else:
            kc4.metric("Sehir Tiyatrosu Seyirci", f"{int(ibb_theater['audience'].sum()):,}" if "audience" in ibb_theater.columns else "0")

        if not ibb_theater.empty and "play_name" in ibb_theater.columns:
            top_play = (
                ibb_theater.groupby("play_name", as_index=False)["total_audience"]
                .max()
                .sort_values("total_audience", ascending=False)
                .head(1)
            )
            if not top_play.empty:
                row = top_play.iloc[0]
                render_insight(
                    "Resmi Kultur Nabzi",
                    f"IBB tiyatro verisinde en cok izlenen oyun **{row['play_name']}** ve toplam seyirci sayisi {int(row['total_audience']):,}. "
                    f"Bu sinyal kullaniciyi dogrudan kultur rehberindeki resmi katmana yonlendirebilir."
                )

        st.divider()

    # ── OTOMATİK INSIGHTS ──
    avg = df["livability_score"].mean()
    gap = df["livability_score"].max() - df["livability_score"].min()
    above_avg = len(df[df["livability_score"] > avg])

    col_i1, col_i2 = st.columns(2)
    with col_i1:
        render_insight(
            "Eşitsizlik Analizi",
            f"İlçeler arası skor farkı {gap:.1f} puan. "
            f"Sadece {above_avg}/{len(df)} ilçe ortalamanın ({avg:.1f}) üzerinde. "
            f"İstanbul'da yaşam kalitesi ilçeden ilçeye büyük farklılık gösteriyor."
        )
    with col_i2:
        # En iyi sağlık ama en kötü trafik gibi çelişki bul
        best_health = df.loc[df["health_score"].idxmax()]
        best_traffic = df.loc[df["traffic_score"].idxmax()] if "traffic_score" in df.columns else None
        if best_traffic is not None:
            render_insight(
                "Dikkat Çekici Bulgu",
                f"En yüksek sağlık skoru: {best_health['district_name']} ({best_health['health_score']:.0f}), "
                f"en rahat trafik: {best_traffic['district_name']} ({best_traffic['traffic_score']:.0f}). "
                f"İyi sağlık altyapısı olan ilçeler genellikle kalabalık ve trafik yoğun.",
                warn=True,
            )

    st.divider()

    # ═══════════════════════════════════════
    # SENİN İÇİN EN İYİ İLÇE
    # ═══════════════════════════════════════
    st.markdown("### Senin İçin En İyi İlçe")
    st.caption("Önceliklerini ayarla, sana en uygun ilçeyi bulalım.")

    col_sliders, col_result = st.columns([1, 1])

    with col_sliders:
        w_health = st.slider("Sağlık ne kadar önemli?", 0, 10, 5, key="w_health")
        w_edu = st.slider("Eğitim ne kadar önemli?", 0, 10, 5, key="w_edu")
        w_infra = st.slider("Altyapı (market, park, ulaşım)", 0, 10, 5, key="w_infra")
        w_crowd = st.slider("Kalabalıktan uzak olma", 0, 10, 3, key="w_crowd")
        w_traffic = st.slider("Trafik rahatlığı", 0, 10, 4, key="w_traffic")
        w_culture = st.slider("Kültür & sanat", 0, 10, 3, key="w_culture")

    total_w = w_health + w_edu + w_infra + w_crowd + w_traffic + w_culture

    with col_result:
        if total_w == 0:
            st.warning("En az bir kriteri sıfırdan büyük yap.")
        else:
            # Normalize ağırlıklar
            weights = {
                "health_score":         w_health / total_w,
                "education_score":      w_edu / total_w,
                "infrastructure_score": w_infra / total_w,
                "crowding_score":       w_crowd / total_w,
                "traffic_score":        w_traffic / total_w,
                "culture_score":        w_culture / total_w,
            }

            scored = df.copy()
            scored["custom_score"] = sum(
                scored[col].fillna(50) * w for col, w in weights.items() if col in scored.columns
            )
            scored = scored.sort_values("custom_score", ascending=False)

            top3 = scored.head(3)

            # Birinciye özel vurgu
            winner = top3.iloc[0]
            color = score_color_hex(winner["custom_score"])
            st.markdown(f"""
            <div style="text-align:center; padding:1.5rem; border-radius:12px;
                        border: 2px solid {color}; background: linear-gradient(135deg, #f8fafc, #f0fdf4);">
                <div style="font-size:0.9rem; color:#64748b;">Senin için en iyi ilçe</div>
                <div style="font-size:2.5rem; font-weight:700; color:{color};">{winner['district_name']}</div>
                <div style="font-size:1.5rem; font-weight:600; color:{color};">{winner['custom_score']:.1f} puan</div>
            </div>
            """, unsafe_allow_html=True)

            st.write("")

            # Top 3 radar
            fig = go.Figure()
            score_cols = ["health_score", "education_score", "infrastructure_score",
                          "crowding_score", "traffic_score", "culture_score"]
            score_labels = ["Sağlık", "Eğitim", "Altyapı", "Kalabalık", "Trafik", "Kültür"]
            available = [c for c in score_cols if c in scored.columns]
            labels = [score_labels[score_cols.index(c)] for c in available]
            colors_radar = ["#10b981", "#3b82f6", "#f59e0b"]

            for i, (_, row) in enumerate(top3.iterrows()):
                vals = [float(row.get(c, 50)) for c in available]
                vals.append(vals[0])
                fig.add_trace(go.Scatterpolar(
                    r=vals,
                    theta=labels + [labels[0]],
                    fill="toself",
                    name=f"#{i+1} {row['district_name']}",
                    line_color=colors_radar[i],
                    opacity=0.7,
                ))

            fig.update_layout(
                polar={"radialaxis": {"visible": True, "range": [0, 100]}},
                height=380,
                margin={"t": 30, "b": 30},
                paper_bgcolor="rgba(0,0,0,0)",
                legend={"orientation": "h", "y": -0.15},
            )
            st.plotly_chart(fig, use_container_width=True)

            # Top 3 detay
            for i, (_, row) in enumerate(top3.iterrows()):
                medal = ["🥇", "🥈", "🥉"][i]
                st.markdown(
                    f"{medal} **{row['district_name']}** — "
                    f"Skor: **{row['custom_score']:.1f}** | "
                    f"Sağlık: {row.get('health_score', 0):.0f} | "
                    f"Eğitim: {row.get('education_score', 0):.0f} | "
                    f"Altyapı: {row.get('infrastructure_score', 0):.0f}"
                )

    st.divider()

    # ── TOP 5 İL ──
    st.markdown("### Türkiye'nin En Yaşanabilir 5 İli")
    if not province_df.empty:
        top5_prov = province_df.head(5)
        cols = st.columns(5)
        medals = ["🥇", "🥈", "🥉", "4.", "5."]
        for i, (_, row) in enumerate(top5_prov.iterrows()):
            with cols[i]:
                render_score_card(
                    f"{medals[i]} {row['province_name']}",
                    row["livability_score"],
                    f"#{i+1} Türkiye"
                )

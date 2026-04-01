"""
Türkiye Yaşanabilirlik Endeksi — Ana uygulama
"""
import streamlit as st

st.set_page_config(
    page_title="Türkiye Yaşanabilirlik Endeksi",
    page_icon="🗺️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS enjekte
from style import inject_css
inject_css()

# ── Sidebar ──
st.sidebar.markdown("## 🗺️ Yaşanabilirlik Endeksi")
st.sidebar.caption("Türkiye'nin en kapsamlı yaşanabilirlik analizi")
st.sidebar.divider()

PAGES = {
    "🏠 Ana Sayfa":          "Öne çıkan istatistikler & senin için en iyi ilçe",
    "🗺️ Türkiye Haritası":  "81 il choropleth harita & sıralama",
    "🏙️ İstanbul İlçeleri": "İlçe bazlı skor & boyut analizi",
    "⚖️ İlçe Karşılaştır":  "Radar chart ile 3 ilçe karşılaştır",
    "📊 Metrik Detay":       "Tesis bazlı detaylı sıralama",
    "🏛️ Kültür Rehberi":    "Müze, galeri, restoran rehberi & gezi önerileri",
}

page = st.sidebar.radio(
    "Sayfa",
    list(PAGES.keys()),
    label_visibility="collapsed",
    captions=list(PAGES.values()),
)

st.sidebar.divider()

# Sidebar bilgi kartı
st.sidebar.markdown("""
**Veri Kaynakları**
- OpenStreetMap (tesis, trafik, kültür)
- İBB Açık Veri (nüfus, kültür indeksi)
- TÜİK 2023 (il nüfus)
- Wikipedia & Wikidata
""")

st.sidebar.divider()
st.sidebar.caption("Geliştirici: Abdülkadir Karakuş")
st.sidebar.caption("[GitHub](https://github.com) · MIT Lisans")

# ── Sayfa Yönlendirme ──
if page == "🏠 Ana Sayfa":
    from views import landing
    landing.render()
elif page == "🗺️ Türkiye Haritası":
    from views import turkey_map
    turkey_map.render()
elif page == "🏙️ İstanbul İlçeleri":
    from views import home
    home.render()
elif page == "⚖️ İlçe Karşılaştır":
    from views import compare
    compare.render()
elif page == "📊 Metrik Detay":
    from views import metrics
    metrics.render()
elif page == "🏛️ Kültür Rehberi":
    from views import museums
    museums.render()

"""
Türkiye İlçe Bazlı Yaşanabilirlik Endeksi — Ana uygulama
"""
import streamlit as st

st.set_page_config(
    page_title="Türkiye Yaşanabilirlik Endeksi",
    page_icon="🗺️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Sidebar navigasyon
st.sidebar.title("🗺️ Yaşanabilirlik Endeksi")
st.sidebar.markdown("Türkiye ilçelerini çok boyutlu metriklerle karşılaştır.")
st.sidebar.divider()

page = st.sidebar.radio(
    "Sayfa",
    ["🏠 Ana Harita", "⚖️ İlçe Karşılaştır", "📊 Metrik Detay"],
    label_visibility="collapsed"
)

st.sidebar.divider()
st.sidebar.caption("Veri kaynakları: OpenStreetMap, İBB Açık Veri, OpenAQ")
st.sidebar.caption("Lisans: MIT | [GitHub](https://github.com)")

# Sayfa yönlendirme
if page == "🏠 Ana Harita":
    from views import home
    home.render()
elif page == "⚖️ İlçe Karşılaştır":
    from views import compare
    compare.render()
elif page == "📊 Metrik Detay":
    from views import metrics
    metrics.render()

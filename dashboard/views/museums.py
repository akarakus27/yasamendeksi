"""İstanbul Kültür & Müze Rehberi — Yeniden tasarlanmış."""
import io
import math
import re
import zipfile
import requests
import pandas as pd
import streamlit as st
import plotly.express as px
import xml.etree.ElementTree as ET
import sys, os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from db import get_cultural_places, get_restaurants
from style import render_hero, render_insight

# ─── SABİTLER ───

CATEGORY_EMOJI = {
    "Müze": "🏛️", "Galeri": "🖼️", "Turistik Alan": "📸",
    "Seyir Terası": "🌅", "Anıt": "🗿", "Arkeolojik Alan": "⛏️",
    "Kale/Saray": "🏰", "Tarihi Kalıntı": "🪨", "Tarihi Yapı": "🏗️",
    "Tarihi Cami": "🕌", "Tarihi Kilise": "⛪", "Tarihi Sinagog": "✡️",
    "Tiyatro": "🎭", "Sinema": "🎬", "Sanat Merkezi": "🎨",
    "İbadet Yeri": "🙏", "Sanat Eseri": "🗽", "Park/Bahçe": "🌳",
    "Kültürel": "✨",
}

# Gezici için önemli kategoriler (park/ibadet varsayılan gizli)
EXPLORE_CATS = [
    "Müze", "Galeri", "Turistik Alan", "Kale/Saray", "Tarihi Yapı",
    "Tarihi Cami", "Tarihi Kilise", "Tarihi Sinagog", "Arkeolojik Alan",
    "Tarihi Kalıntı", "Anıt", "Seyir Terası", "Sanat Eseri",
    "Sanat Merkezi", "Tiyatro", "Sinema", "Kültürel",
]

CUISINE_EMOJI = {
    "Türk Mutfağı": "🥙", "Kebap": "🍢", "Balık": "🐟",
    "Deniz Ürünleri": "🦐", "Pizza": "🍕", "Burger": "🍔",
    "Kahvaltı": "🍳", "Kafe": "☕", "Tatlı/Pastane": "🍰", "Dondurma": "🍦",
}

# Tema turları — ilçe bazlı + kategori filtresi
THEME_TOURS = {
    "🕌 Osmanlı & İslam": {
        "desc": "İmparatorluğun izinde — camiler, saraylar, türbeler",
        "districts": ["Fatih", "Eyüpsultan", "Üsküdar", "Beşiktaş"],
        "categories": ["Tarihi Cami", "Kale/Saray", "Tarihi Yapı", "Müze", "Anıt"],
    },
    "⛪ Bizans & Antik": {
        "desc": "Konstantinopolis'in gizli mirası",
        "districts": ["Fatih", "Beyoğlu", "Kadıköy", "Üsküdar"],
        "categories": ["Tarihi Kilise", "Arkeolojik Alan", "Tarihi Kalıntı", "Müze"],
    },
    "🎨 Modern Sanat & Kültür": {
        "desc": "Galeri, müze, sanat merkezi — çağdaş İstanbul",
        "districts": ["Beyoğlu", "Kadıköy", "Beşiktaş", "Şişli"],
        "categories": ["Galeri", "Sanat Merkezi", "Sanat Eseri", "Müze"],
    },
    "📸 Turistik Klasikler": {
        "desc": "İlk kez gelenler için mutlaka görülmesi gerekenler",
        "districts": ["Fatih", "Beyoğlu", "Beşiktaş", "Üsküdar"],
        "categories": ["Turistik Alan", "Müze", "Kale/Saray", "Seyir Terası"],
    },
    "🌅 Manzara & Doğa": {
        "desc": "Boğaz manzarası, tepeler, tarihi parklar",
        "districts": ["Sarıyer", "Beykoz", "Adalar", "Üsküdar", "Beşiktaş"],
        "categories": ["Seyir Terası", "Park/Bahçe", "Turistik Alan"],
    },
}

IBB_LIBRARY_URL = (
    "https://data.ibb.gov.tr/dataset/2afda6c7-e8a6-4945-ade6-0be094797fbc/"
    "resource/2ee4476c-9984-43de-96de-7aeda4da9aee/download/"
    "ibb-kutuphaneleri-lokasyon-calma-gun-ve-saatleri-verisi_2025.xlsx"
)
IBB_MUSEUM_URL = (
    "https://data.ibb.gov.tr/dataset/408fb794-90e8-4672-94d1-54b9e1510c10/"
    "resource/016346da-e85d-4eda-b689-d6c4b6ad7fee/download/"
    "ibb-muzeleri-lokasyon-calma-gun-ve-saatleri_2025.xlsx"
)
IBB_CULTURE_CENTER_URL = (
    "https://data.ibb.gov.tr/dataset/d299950a-3476-4576-967a-9ab7bbe2aa06/"
    "resource/9f16f741-742f-41f8-9e36-918fb7fc2a7f/download/"
    "kultur-merkezleri-veri-seti_.xlsx"
)
IBB_CULTURAL_EVENTS_URL = (
    "https://data.ibb.gov.tr/dataset/3f4a8569-35c3-49f9-bab0-93e5b345da24/"
    "resource/6b76694d-71e2-4af1-ba53-44f26283e549/download/"
    "gercekletirilen-kulturel-etkinlik-tur-ve-saylar-2018_2025.xlsx"
)
IBB_THEATER_STATS_URL = (
    "https://data.ibb.gov.tr/dataset/1369206f-ea9d-4a6b-8a11-0b13bd652455/"
    "resource/ef46da0b-ee71-4994-8a8b-dc07e4ccb2c5/download/"
    "sehir-tiyatrolari-oyun-istatistigi.xlsx"
)

DISTRICT_NAMES = [
    "Adalar", "Arnavutkoy", "Atasehir", "Avcilar", "Bagcilar", "Bahcelievler",
    "Bakirkoy", "Basaksehir", "Bayrampasa", "Besiktas", "Beykoz", "Beylikduzu",
    "Beyoglu", "Buyukcekmece", "Catalca", "Cekmekoy", "Esenler", "Esenyurt",
    "Eyupsultan", "Fatih", "Gaziosmanpasa", "Gungoren", "Kadikoy", "Kagithane",
    "Kartal", "Kucukcekmece", "Maltepe", "Pendik", "Sancaktepe", "Sariyer",
    "Silivri", "Sile", "Sisli", "Sultanbeyli", "Sultangazi", "Tuzla",
    "Umraniye", "Uskudar", "Zeytinburnu",
]


# ─── API FONKSİYONLAR ───

@st.cache_data(ttl=86400, show_spinner=False)
def fetch_wikipedia_summary(wiki_tag: str) -> dict | None:
    if not wiki_tag or ":" not in str(wiki_tag):
        return None
    lang, title = str(wiki_tag).split(":", 1)
    url = f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{title.strip().replace(' ', '_')}"
    try:
        r = requests.get(url, timeout=6, headers={"User-Agent": "livability-dashboard/1.0"})
        if r.status_code == 200:
            d = r.json()
            return {
                "extract": d.get("extract", ""),
                "thumbnail": (d.get("thumbnail") or {}).get("source"),
                "url": d.get("content_urls", {}).get("desktop", {}).get("page", ""),
            }
    except Exception:
        pass
    return None


@st.cache_data(ttl=86400, show_spinner=False)
def fetch_wikidata_detail(qid: str) -> dict | None:
    if not qid:
        return None
    url = (
        f"https://www.wikidata.org/w/api.php?action=wbgetentities"
        f"&ids={qid}&format=json&languages=tr|en&props=claims|descriptions"
    )
    try:
        r = requests.get(url, timeout=6, headers={"User-Agent": "livability-dashboard/1.0"})
        if r.status_code != 200:
            return None
        entity = r.json().get("entities", {}).get(qid, {})
        claims = entity.get("claims", {})

        def claim_val(prop):
            vals = claims.get(prop, [])
            if not vals:
                return ""
            snak = vals[0].get("mainsnak", {}).get("datavalue", {})
            v = snak.get("value", "")
            return str(v.get("time", v.get("id", ""))) if isinstance(v, dict) else str(v)

        inception = claim_val("P571")
        if inception and "T" in inception:
            inception = inception.split("T")[0].lstrip("+").split("-")[0]

        desc = (
            (entity.get("descriptions") or {}).get("tr", {}).get("value")
            or (entity.get("descriptions") or {}).get("en", {}).get("value", "")
        )
        return {"inception": inception, "description": desc}
    except Exception:
        return None


@st.cache_data(ttl=86400, show_spinner=False)
def fetch_wikimedia_photo(title: str) -> str | None:
    url = (
        f"https://commons.wikimedia.org/w/api.php"
        f"?action=query&format=json&generator=search"
        f"&gsrsearch={requests.utils.quote(title)}&gsrnamespace=6&gsrlimit=1"
        f"&prop=imageinfo&iiprop=url&iiurlwidth=400"
    )
    try:
        r = requests.get(url, timeout=6, headers={"User-Agent": "livability-dashboard/1.0"})
        if r.status_code != 200:
            return None
        pages = r.json().get("query", {}).get("pages", {})
        for page in pages.values():
            info = page.get("imageinfo", [{}])[0]
            return info.get("thumburl") or info.get("url")
    except Exception:
        return None


def haversine_km(lat1, lon1, lat2, lon2) -> float:
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2))
         * math.sin(dlon / 2) ** 2)
    return R * 2 * math.asin(math.sqrt(a))


def gmaps_url(lat, lon, name="") -> str:
    if lat and lon:
        return f"https://www.google.com/maps/search/?api=1&query={lat},{lon}"
    return f"https://www.google.com/maps/search/?api=1&query={requests.utils.quote(name + ' Istanbul')}"


def _slugify_text(value: str) -> str:
    text = str(value or "").strip().lower()
    repl = {
        "ç": "c", "ğ": "g", "ı": "i", "İ": "i", "ö": "o",
        "ş": "s", "ü": "u",
    }
    for old, new in repl.items():
        text = text.replace(old, new)
    return re.sub(r"[^a-z0-9]+", "", text)


def _extract_district(text: str) -> str:
    slugged = _slugify_text(text)
    for district in DISTRICT_NAMES:
        if _slugify_text(district) in slugged:
            return district
    return ""


def _fetch_binary(url: str) -> bytes:
    response = requests.get(url, timeout=20, headers={"User-Agent": "livability-dashboard/1.0"})
    response.raise_for_status()
    return response.content


def _xlsx_to_dataframe(content: bytes) -> pd.DataFrame:
    ns = {"a": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(io.BytesIO(content)) as book:
        shared = []
        if "xl/sharedStrings.xml" in book.namelist():
            root = ET.fromstring(book.read("xl/sharedStrings.xml"))
            for item in root.findall("a:si", ns):
                parts = [node.text or "" for node in item.iterfind(".//a:t", ns)]
                shared.append("".join(parts))

        sheet = ET.fromstring(book.read("xl/worksheets/sheet1.xml"))
        rows = []
        for row in sheet.findall(".//a:sheetData/a:row", ns):
            values = []
            for cell in row.findall("a:c", ns):
                cell_type = cell.get("t")
                value_node = cell.find("a:v", ns)
                inline_node = cell.find("a:is/a:t", ns)
                value = ""
                if value_node is not None and value_node.text is not None:
                    value = value_node.text
                    if cell_type == "s" and value:
                        value = shared[int(value)]
                elif inline_node is not None and inline_node.text is not None:
                    value = inline_node.text
                values.append(str(value).strip())
            if any(values):
                rows.append(values)

    if not rows:
        return pd.DataFrame()

    width = max(len(row) for row in rows)
    padded = [row + [""] * (width - len(row)) for row in rows]
    header = [col if col else f"column_{idx}" for idx, col in enumerate(padded[0], start=1)]
    return pd.DataFrame(padded[1:], columns=header)


def _clean_ibb_name(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def _normalize_yes_no(value: str) -> str:
    slug = _slugify_text(value)
    if slug in {"var", "evet"}:
        return "Var"
    if slug in {"yok", "hayir"}:
        return "Yok"
    return str(value or "").strip()


@st.cache_data(ttl=86400, show_spinner=False)
def get_ibb_libraries() -> pd.DataFrame:
    df = _xlsx_to_dataframe(_fetch_binary(IBB_LIBRARY_URL))
    if df.empty:
        return df
    renamed = df.rename(columns={
        "Kütüphane Adı": "name",
        "İlçe Adı": "district_name",
        "Açılış Yılı": "opening_year",
        "Adres": "address",
        "Telefon": "phone",
        "Çalışma Saatleri": "opening_hours",
        "Çalışma Günleri": "open_days",
    }).copy()
    renamed["source"] = "Kutuphane"
    renamed["name"] = renamed["name"].map(_clean_ibb_name)
    renamed["district_name"] = renamed["district_name"].map(_clean_ibb_name)
    return renamed


@st.cache_data(ttl=86400, show_spinner=False)
def get_ibb_museums() -> pd.DataFrame:
    df = _xlsx_to_dataframe(_fetch_binary(IBB_MUSEUM_URL))
    if df.empty:
        return df
    renamed = df.rename(columns={
        "Müze Adı": "name",
        "İlçe Adı": "district_name",
        "Açılış Yılı": "opening_year",
        "Adres": "address",
        "Telefon": "phone",
        "Çalışma Saatleri": "opening_hours",
        "Çalışma Günleri": "open_days",
    }).copy()
    renamed["source"] = "IBB Muzesi"
    renamed["name"] = renamed["name"].map(_clean_ibb_name)
    renamed["district_name"] = renamed["district_name"].map(_clean_ibb_name)
    return renamed


@st.cache_data(ttl=86400, show_spinner=False)
def get_ibb_culture_centers() -> pd.DataFrame:
    df = _xlsx_to_dataframe(_fetch_binary(IBB_CULTURE_CENTER_URL))
    if df.empty:
        return df
    renamed = df.rename(columns={
        "KÜLTÜR MERKEZİ ADI": "name",
        "ADRES": "address",
        "AÇILIŞ_KAPANIŞ SAATİ": "opening_hours",
        "ÇOCUK BİRİMİ": "child_unit",
    }).copy()
    renamed["name"] = renamed["name"].map(_clean_ibb_name)
    renamed["address"] = renamed["address"].map(_clean_ibb_name)
    renamed["district_name"] = renamed["address"].map(_extract_district)
    renamed["child_unit"] = renamed["child_unit"].map(_normalize_yes_no)
    renamed["source"] = "Kultur Merkezi"
    return renamed


@st.cache_data(ttl=86400, show_spinner=False)
def get_ibb_cultural_events() -> pd.DataFrame:
    df = _xlsx_to_dataframe(_fetch_binary(IBB_CULTURAL_EVENTS_URL))
    if df.empty or "Yıl" not in df.columns:
        return pd.DataFrame()
    event_cols = [col for col in df.columns if col != "Yıl"]
    for col in event_cols:
        df[col] = pd.to_numeric(df[col].astype(str).str.replace(",", ".", regex=False), errors="coerce").fillna(0)
    melted = df.melt(id_vars=["Yıl"], value_vars=event_cols, var_name="event_type", value_name="count")
    melted = melted.rename(columns={"Yıl": "year"})
    melted["year"] = pd.to_numeric(melted["year"], errors="coerce")
    return melted.dropna(subset=["year"])


def _find_column(columns: list[str], pattern: str) -> str | None:
    target = _slugify_text(pattern)
    for col in columns:
        if target in _slugify_text(col):
            return col
    return None


@st.cache_data(ttl=86400, show_spinner=False)
def get_ibb_theater_stats() -> pd.DataFrame:
    df = _xlsx_to_dataframe(_fetch_binary(IBB_THEATER_STATS_URL))
    if df.empty:
        return df

    col_map = {
        "play_name": _find_column(df.columns.tolist(), "oyunadi"),
        "total_audience": _find_column(df.columns.tolist(), "toplamseyircisayisi"),
        "avg_occupancy": _find_column(df.columns.tolist(), "dolulukoranortalamasi"),
        "stage_name": _find_column(df.columns.tolist(), "sahneadi"),
        "audience": _find_column(df.columns.tolist(), "seyircisayisi"),
        "capacity": _find_column(df.columns.tolist(), "koltukkapasitesi"),
        "month": _find_column(df.columns.tolist(), "ay"),
        "play_type": _find_column(df.columns.tolist(), "oyunturu"),
    }
    usable = {new: old for new, old in col_map.items() if old}
    cleaned = df.rename(columns={old: new for new, old in usable.items()}).copy()
    for metric in ["total_audience", "avg_occupancy", "audience", "capacity"]:
        if metric in cleaned.columns:
            cleaned[metric] = pd.to_numeric(
                cleaned[metric].astype(str).str.replace(",", ".", regex=False),
                errors="coerce",
            )
    for col in ["play_name", "stage_name", "month", "play_type"]:
        if col in cleaned.columns:
            cleaned[col] = cleaned[col].map(_clean_ibb_name)
    return cleaned


def get_ibb_place_directory() -> pd.DataFrame:
    frames = [get_ibb_libraries(), get_ibb_museums(), get_ibb_culture_centers()]
    frames = [frame for frame in frames if frame is not None and not frame.empty]
    if not frames:
        return pd.DataFrame()
    combined = pd.concat(frames, ignore_index=True, sort=False).fillna("")
    return combined


@st.cache_data(ttl=86400, show_spinner=False)
def get_ibb_libraries() -> pd.DataFrame:
    df = _xlsx_to_dataframe(_fetch_binary(IBB_LIBRARY_URL))
    if df.empty:
        return df
    col_map = {
        "name": _find_column(df.columns.tolist(), "kutuphaneadi"),
        "district_name": _find_column(df.columns.tolist(), "ilceadi"),
        "opening_year": _find_column(df.columns.tolist(), "acilisyili"),
        "address": _find_column(df.columns.tolist(), "adres"),
        "phone": _find_column(df.columns.tolist(), "telefon"),
        "opening_hours": _find_column(df.columns.tolist(), "calismasaatleri"),
        "open_days": _find_column(df.columns.tolist(), "calismagunleri"),
    }
    renamed = df.rename(columns={old: new for new, old in col_map.items() if old}).copy()
    renamed["source"] = "Kutuphane"
    for col in ["name", "district_name", "address", "phone", "opening_hours", "open_days"]:
        if col in renamed.columns:
            renamed[col] = renamed[col].map(_clean_ibb_name)
    return renamed


@st.cache_data(ttl=86400, show_spinner=False)
def get_ibb_museums() -> pd.DataFrame:
    df = _xlsx_to_dataframe(_fetch_binary(IBB_MUSEUM_URL))
    if df.empty:
        return df
    col_map = {
        "name": _find_column(df.columns.tolist(), "muzeadi"),
        "district_name": _find_column(df.columns.tolist(), "ilceadi"),
        "opening_year": _find_column(df.columns.tolist(), "acilisyili"),
        "address": _find_column(df.columns.tolist(), "adres"),
        "phone": _find_column(df.columns.tolist(), "telefon"),
        "opening_hours": _find_column(df.columns.tolist(), "calismasaatleri"),
        "open_days": _find_column(df.columns.tolist(), "calismagunleri"),
    }
    renamed = df.rename(columns={old: new for new, old in col_map.items() if old}).copy()
    renamed["source"] = "IBB Muzesi"
    for col in ["name", "district_name", "address", "phone", "opening_hours", "open_days"]:
        if col in renamed.columns:
            renamed[col] = renamed[col].map(_clean_ibb_name)
    return renamed


@st.cache_data(ttl=86400, show_spinner=False)
def get_ibb_culture_centers() -> pd.DataFrame:
    df = _xlsx_to_dataframe(_fetch_binary(IBB_CULTURE_CENTER_URL))
    if df.empty:
        return df
    col_map = {
        "name": _find_column(df.columns.tolist(), "kulturmerkeziadi"),
        "address": _find_column(df.columns.tolist(), "adres"),
        "opening_hours": _find_column(df.columns.tolist(), "aciliskapanissaati"),
        "child_unit": _find_column(df.columns.tolist(), "cocukbirimi"),
    }
    renamed = df.rename(columns={old: new for new, old in col_map.items() if old}).copy()
    renamed["source"] = "Kultur Merkezi"
    if "name" in renamed.columns:
        renamed["name"] = renamed["name"].map(_clean_ibb_name)
    if "address" in renamed.columns:
        renamed["address"] = renamed["address"].map(_clean_ibb_name)
        renamed["district_name"] = renamed["address"].map(_extract_district)
    if "child_unit" in renamed.columns:
        renamed["child_unit"] = renamed["child_unit"].map(_normalize_yes_no)
    return renamed


@st.cache_data(ttl=86400, show_spinner=False)
def get_ibb_cultural_events() -> pd.DataFrame:
    df = _xlsx_to_dataframe(_fetch_binary(IBB_CULTURAL_EVENTS_URL))
    year_col = _find_column(df.columns.tolist(), "yil") if not df.empty else None
    if df.empty or not year_col:
        return pd.DataFrame()
    event_cols = [col for col in df.columns if col != year_col]
    for col in event_cols:
        df[col] = pd.to_numeric(df[col].astype(str).str.replace(",", ".", regex=False), errors="coerce").fillna(0)
    melted = df.melt(id_vars=[year_col], value_vars=event_cols, var_name="event_type", value_name="count")
    melted = melted.rename(columns={year_col: "year"})
    melted["year"] = pd.to_numeric(melted["year"], errors="coerce")
    return melted.dropna(subset=["year"])


def get_ibb_place_directory() -> pd.DataFrame:
    frames = [get_ibb_libraries(), get_ibb_museums(), get_ibb_culture_centers()]
    frames = [frame for frame in frames if frame is not None and not frame.empty]
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True, sort=False).fillna("")


@st.cache_data(ttl=86400, show_spinner=False)
def get_ibb_theater_stats() -> pd.DataFrame:
    df = _xlsx_to_dataframe(_fetch_binary(IBB_THEATER_STATS_URL))
    if df.empty:
        return df

    def pick(include: str, exclude: str | None = None) -> str | None:
        for col in df.columns.tolist():
            normalized = _slugify_text(col)
            if include in normalized and (exclude is None or exclude not in normalized):
                return col
        return None

    col_map = {
        "play_name": pick("oyunadi"),
        "total_audience": pick("toplamseyircisayisi"),
        "avg_occupancy": pick("dolulukoranortalamasi"),
        "stage_name": pick("sahneadi"),
        "audience": pick("seyircisayisi", exclude="toplam"),
        "capacity": pick("koltukkapasitesi", exclude="toplam"),
        "month": pick("ay"),
        "play_type": pick("oyunturu"),
    }
    cleaned = df.rename(columns={old: new for new, old in col_map.items() if old}).copy()
    for metric in ["total_audience", "avg_occupancy", "audience", "capacity"]:
        if metric in cleaned.columns:
            cleaned[metric] = pd.to_numeric(
                cleaned[metric].astype(str).str.replace(",", ".", regex=False),
                errors="coerce",
            )
    for col in ["play_name", "stage_name", "month", "play_type"]:
        if col in cleaned.columns:
            cleaned[col] = cleaned[col].map(_clean_ibb_name)
    return cleaned


# ─── MEKAN KARTI ───

def render_place_card(row, restaurants_df=None, idx=0, compact=False):
    """Bir mekan kartı render eder."""
    emoji = CATEGORY_EMOJI.get(row.get("category", ""), "📍")
    osm_key = row.get("osm_id") or str(idx)

    with st.container(border=True):
        # Başlık + konum
        st.markdown(f"**{emoji} {row['name']}**")

        # Üst bilgi satırı
        meta = []
        if row.get("fee"):
            meta.append({"yes": "💰 Ücretli", "no": "🆓 Ücretsiz"}.get(str(row["fee"]), f"💰 {row['fee']}"))
        if row.get("opening_hours"):
            meta.append(f"🕐 {row['opening_hours']}")
        if row.get("phone"):
            meta.append(f"📞 {row['phone']}")
        if row.get("address"):
            meta.append(f"📍 {row['address']}")
        if meta:
            st.caption("  •  ".join(meta))

        # Wikidata bilgisi (kuruluş yılı)
        wd_str = str(row.get("wikidata") or "")
        if wd_str and wd_str.startswith("Q"):
            wd = fetch_wikidata_detail(wd_str)
            if wd and (wd.get("inception") or wd.get("description")):
                parts = []
                if wd.get("inception"):
                    parts.append(f"🗓️ **{wd['inception']}**")
                if wd.get("description"):
                    parts.append(wd["description"])
                st.caption(" · ".join(parts))

        # Linkler
        link_parts = []
        gm = gmaps_url(row.get("lat"), row.get("lon"), row["name"])
        link_parts.append(f"[🗺️ Google Maps]({gm})")
        if row.get("website"):
            link_parts.append(f"[🌐 Web]({row['website']})")
        wiki_str = str(row.get("wikipedia") or "")
        if wiki_str and ":" in wiki_str:
            lang, title = wiki_str.split(":", 1)
            link_parts.append(f"[📖 Wikipedia](https://{lang}.wikipedia.org/wiki/{title.replace(' ', '_')})")
        st.markdown(" · ".join(link_parts))

        if not compact:
            # Wikipedia özeti
            if wiki_str and ":" in wiki_str:
                with st.expander("📚 Hakkında"):
                    info = fetch_wikipedia_summary(wiki_str)
                    _img = str(row.get("image") or "")
                    photo = (_img if _img.startswith("http") else "") or (info or {}).get("thumbnail")
                    if not photo:
                        photo = fetch_wikimedia_photo(row["name"])

                    if info and info.get("extract"):
                        if photo:
                            ic, tc = st.columns([1, 2])
                            ic.image(photo, use_container_width=True)
                            tc.write(info["extract"][:600] + ("..." if len(info["extract"]) > 600 else ""))
                            tc.markdown(f"[Devamını oku →]({info['url']})")
                        else:
                            st.write(info["extract"][:600] + ("..." if len(info["extract"]) > 600 else ""))
                            st.markdown(f"[Devamını oku →]({info['url']})")
                    elif photo:
                        st.image(photo, use_container_width=True)

            # Yakınında ne yenir
            if (restaurants_df is not None and not restaurants_df.empty
                    and row.get("lat") and row.get("lon")):
                nearby = restaurants_df.dropna(subset=["lat", "lon"]).copy()
                nearby["dist_km"] = nearby.apply(
                    lambda r: haversine_km(float(row["lat"]), float(row["lon"]), float(r["lat"]), float(r["lon"])),
                    axis=1,
                )
                nearby = nearby[nearby["dist_km"] <= 0.5].nsmallest(4, "dist_km")
                if not nearby.empty:
                    with st.expander(f"🍽️ Yakınında ({len(nearby)} mekan · 500m)"):
                        for _, r in nearby.iterrows():
                            cue = CUISINE_EMOJI.get(r.get("cuisine", ""), "🍴")
                            parts = [f"{cue} **{r['name']}**"]
                            if r.get("cuisine"):
                                parts.append(f"— {r['cuisine']}")
                            parts.append(f"• `{r['dist_km']*1000:.0f}m`")
                            gm_r = gmaps_url(r.get("lat"), r.get("lon"), r["name"])
                            parts.append(f"[🗺️]({gm_r})")
                            st.markdown(" ".join(parts))

        # Favorilere ekle
        favs = st.session_state.get("favorites", set())
        is_fav = row["name"] in favs
        if st.button(
            "❤️ Favoriden çıkar" if is_fav else "🤍 Favoriye ekle",
            key=f"fav_{osm_key}_{idx}",
        ):
            if is_fav:
                favs.discard(row["name"])
            else:
                favs.add(row["name"])
            st.session_state["favorites"] = favs
            st.rerun()


# ─── TAB: KEŞFET ───

def tab_explore(df, restaurants_df):
    """Harita + filtreli liste."""
    col_d, col_c, col_all = st.columns([2, 2, 1])
    with col_d:
        districts = ["Tüm İlçeler"] + sorted(df["district_name"].unique().tolist())
        sel_dist = st.selectbox("İlçe", districts, key="expl_dist")
    with col_c:
        categories = ["Tüm Kategoriler"] + [c for c in EXPLORE_CATS if c in df["category"].unique()]
        sel_cat = st.selectbox("Kategori", categories, key="expl_cat")
    with col_all:
        st.markdown("<br>", unsafe_allow_html=True)
        show_all = st.checkbox("Park & İbadet dahil", value=False, key="expl_all")

    # Filtrele
    filtered = df.copy()
    if not show_all and sel_cat == "Tüm Kategoriler":
        filtered = filtered[~filtered["category"].isin(["İbadet Yeri", "Park/Bahçe"])]
    if sel_dist != "Tüm İlçeler":
        filtered = filtered[filtered["district_name"] == sel_dist]
    if sel_cat != "Tüm Kategoriler":
        filtered = filtered[filtered["category"] == sel_cat]

    st.caption(f"📍 {len(filtered)} mekan")

    # Harita
    map_df = filtered.dropna(subset=["lat", "lon"])
    if not map_df.empty:
        fig = px.scatter_mapbox(
            map_df, lat="lat", lon="lon", color="category", hover_name="name",
            hover_data={"district_name": True, "category": True, "lat": False, "lon": False},
            zoom=10 if sel_dist == "Tüm İlçeler" else 12,
            center={"lat": map_df["lat"].astype(float).mean(), "lon": map_df["lon"].astype(float).mean()},
            height=500, mapbox_style="open-street-map",
            labels={"district_name": "İlçe", "category": "Tür"},
        )
        fig.update_layout(margin={"r": 0, "t": 0, "l": 0, "b": 0}, legend_title_text="Kategori")
        st.plotly_chart(fig, use_container_width=True)

    # İlçe seçiliyse → mekanları kategori gruplarıyla göster
    if sel_dist != "Tüm İlçeler":
        for cat in EXPLORE_CATS:
            cat_df = filtered[filtered["category"] == cat]
            if cat_df.empty:
                continue
            emoji = CATEGORY_EMOJI.get(cat, "📍")
            with st.expander(f"{emoji} {cat} ({len(cat_df)})", expanded=(cat == "Müze")):
                for idx, (_, row) in enumerate(cat_df.iterrows()):
                    render_place_card(row, restaurants_df, idx)
    else:
        # Tüm ilçeler modunda → ilçe bazlı dağılım chart + top ilçeler
        st.divider()
        st.markdown("##### İlçe Bazlı Kültürel Zenginlik")
        dist_counts = (
            filtered.groupby("district_name")
            .size()
            .reset_index(name="count")
            .sort_values("count", ascending=True)
        )
        fig2 = px.bar(
            dist_counts, x="count", y="district_name", orientation="h",
            color="count", color_continuous_scale=["#fef3c7", "#f59e0b", "#d97706"],
            height=max(350, len(dist_counts) * 22),
            labels={"count": "Mekan Sayısı", "district_name": "İlçe"},
        )
        fig2.update_layout(
            coloraxis_showscale=False,
            plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig2, use_container_width=True)

        # Top 3 ilçeyi direkt aç
        top3_dist = dist_counts.nlargest(3, "count")["district_name"].tolist()
        for district in top3_dist:
            d_df = filtered[filtered["district_name"] == district]
            with st.expander(f"📍 {district} ({len(d_df)} mekan)", expanded=False):
                for cat in EXPLORE_CATS:
                    cat_df = d_df[d_df["category"] == cat]
                    if cat_df.empty:
                        continue
                    st.markdown(f"**{CATEGORY_EMOJI.get(cat, '📍')} {cat} ({len(cat_df)})**")
                    for idx, (_, row) in enumerate(cat_df.iterrows()):
                        render_place_card(row, restaurants_df, idx, compact=True)


# ─── TAB: GÜN PLANLA ───

def tab_day_plan(df, restaurants_df):
    """Bugün Nereye Gideyim? + Tema Turları."""

    # Tema turları
    st.markdown("##### Hazır Tema Turları")
    tour_cols = st.columns(len(THEME_TOURS))
    selected_tour = None
    for i, (name, info) in enumerate(THEME_TOURS.items()):
        with tour_cols[i]:
            st.markdown(f"**{name}**")
            st.caption(info["desc"])
            if st.button("Keşfet", key=f"tour_{i}", use_container_width=True):
                selected_tour = name

    if selected_tour:
        tour = THEME_TOURS[selected_tour]
        tour_df = df[
            (df["district_name"].isin(tour["districts"]))
            & (df["category"].isin(tour["categories"]))
        ]
        if tour_df.empty:
            st.warning("Bu tur için mekan bulunamadı.")
        else:
            st.divider()
            st.markdown(f"### {selected_tour}")
            st.caption(f"{len(tour_df)} mekan · {', '.join(tour['districts'])}")

            # Harita
            map_df = tour_df.dropna(subset=["lat", "lon"])
            if not map_df.empty:
                fig = px.scatter_mapbox(
                    map_df, lat="lat", lon="lon", color="category", hover_name="name",
                    hover_data={"district_name": True, "category": True, "lat": False, "lon": False},
                    zoom=11, height=420, mapbox_style="open-street-map",
                    center={"lat": map_df["lat"].astype(float).mean(), "lon": map_df["lon"].astype(float).mean()},
                )
                fig.update_layout(margin={"r": 0, "t": 0, "l": 0, "b": 0})
                st.plotly_chart(fig, use_container_width=True)

            # Wikipedia'lı olanları öne al
            has_wiki = tour_df[tour_df["wikipedia"].fillna("") != ""]
            no_wiki = tour_df[tour_df["wikipedia"].fillna("") == ""]
            prioritized = pd.concat([has_wiki, no_wiki])

            for idx, (_, row) in enumerate(prioritized.head(12).iterrows()):
                render_place_card(row, restaurants_df, idx)

    st.divider()

    # Rastgele öner
    st.markdown("##### 🎲 Bana Rastgele Öner")
    rc1, rc2, rc3 = st.columns([2, 2, 1])
    with rc1:
        cats = ["Farketmez"] + [c for c in EXPLORE_CATS if c in df["category"].unique()]
        pick_cat = st.selectbox("Kategori", cats, key="rnd_cat")
    with rc2:
        dists = ["Farketmez"] + sorted(df["district_name"].unique().tolist())
        pick_dist = st.selectbox("İlçe", dists, key="rnd_dist")
    with rc3:
        st.markdown("<br>", unsafe_allow_html=True)
        go_btn = st.button("🎲 Öner!", key="rnd_btn", use_container_width=True)

    if go_btn:
        pool = df[~df["category"].isin(["İbadet Yeri", "Park/Bahçe"])].copy()
        if pick_cat != "Farketmez":
            pool = pool[pool["category"] == pick_cat]
        if pick_dist != "Farketmez":
            pool = pool[pool["district_name"] == pick_dist]

        if pool.empty:
            st.warning("Uygun mekan bulunamadı.")
        else:
            # Wikipedia'lı olanlara öncelik
            with_wiki = pool[pool["wikipedia"].fillna("") != ""]
            picks = with_wiki.sample(min(3, len(with_wiki))) if len(with_wiki) >= 3 else pool.sample(min(3, len(pool)))

            st.success(f"İşte {len(picks)} öneri!")
            for idx, (_, row) in enumerate(picks.iterrows()):
                render_place_card(row, restaurants_df, idx + 1000)


# ─── TAB: YEME-İÇME ───

def tab_food(restaurants_df):
    """Yeme-İçme haritası ve filtreleri."""
    if restaurants_df is None or restaurants_df.empty:
        st.warning("Restoran verisi yüklenmedi.")
        return

    c1, c2 = st.columns([1, 1])
    with c1:
        dists = ["Tüm İlçeler"] + sorted(restaurants_df["district_name"].unique().tolist())
        sel_dist = st.selectbox("İlçe", dists, key="food_dist")
    with c2:
        cuisines = ["Tümü"] + sorted(restaurants_df[restaurants_df["cuisine"] != ""]["cuisine"].unique().tolist())
        sel_cuisine = st.selectbox("Mutfak", cuisines, key="food_cuisine")

    filtered = restaurants_df.copy()
    if sel_dist != "Tüm İlçeler":
        filtered = filtered[filtered["district_name"] == sel_dist]
    if sel_cuisine != "Tümü":
        filtered = filtered[filtered["cuisine"] == sel_cuisine]

    # Metrikler
    mc1, mc2, mc3 = st.columns(3)
    mc1.metric("Mekan", len(filtered))
    mc2.metric("Mutfak bilgisi olan", len(filtered[filtered["cuisine"] != ""]))
    mc3.metric("Açılış saati olan", len(filtered[filtered["opening_hours"].fillna("") != ""]))

    # Harita
    map_df = filtered.dropna(subset=["lat", "lon"]).head(500)  # performans
    if not map_df.empty:
        fig = px.scatter_mapbox(
            map_df, lat="lat", lon="lon",
            color="amenity_type",
            hover_name="name",
            hover_data={"district_name": True, "cuisine": True, "amenity_type": True, "lat": False, "lon": False},
            zoom=10 if sel_dist == "Tüm İlçeler" else 13,
            center={"lat": map_df["lat"].astype(float).mean(), "lon": map_df["lon"].astype(float).mean()},
            height=500, mapbox_style="open-street-map",
            labels={"amenity_type": "Tür", "district_name": "İlçe", "cuisine": "Mutfak"},
        )
        fig.update_layout(margin={"r": 0, "t": 0, "l": 0, "b": 0})
        st.plotly_chart(fig, use_container_width=True)

    # Mutfak dağılımı
    if sel_dist != "Tüm İlçeler":
        cuisine_counts = filtered[filtered["cuisine"] != ""].groupby("cuisine").size().reset_index(name="count").sort_values("count", ascending=False).head(10)
        if not cuisine_counts.empty:
            st.markdown("##### Popüler Mutfaklar")
            fig2 = px.bar(
                cuisine_counts, x="count", y="cuisine", orientation="h",
                color="count", color_continuous_scale=["#fef3c7", "#f97316"],
                height=300,
                labels={"count": "Mekan Sayısı", "cuisine": "Mutfak"},
            )
            fig2.update_layout(coloraxis_showscale=False, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig2, use_container_width=True)

    # Mekan listesi (ilk 20)
    if sel_dist != "Tüm İlçeler":
        st.markdown("##### Mekanlar")
        for _, r in filtered.head(20).iterrows():
            cue = CUISINE_EMOJI.get(r.get("cuisine", ""), "🍴")
            with st.container(border=True):
                parts = [f"**{cue} {r['name']}**"]
                if r.get("cuisine"):
                    parts.append(f"— {r['cuisine']}")
                st.markdown(" ".join(parts))
                meta = []
                if r.get("opening_hours"):
                    meta.append(f"🕐 {r['opening_hours']}")
                if r.get("phone"):
                    meta.append(f"📞 {r['phone']}")
                if r.get("address"):
                    meta.append(f"📍 {r['address']}")
                if meta:
                    st.caption("  •  ".join(meta))
                gm = gmaps_url(r.get("lat"), r.get("lon"), r["name"])
                lnk = f"[🗺️ Google Maps]({gm})"
                if r.get("website"):
                    lnk += f" · [🌐 Web]({r['website']})"
                st.markdown(lnk)


# ─── TAB: İSTATİSTİKLER ───

def tab_stats(df):
    """Kültürel zenginlik istatistikleri."""
    # Kategori dağılımı
    explore_df = df[~df["category"].isin(["İbadet Yeri", "Park/Bahçe"])]

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("##### Kategori Dağılımı")
        cat_counts = explore_df.groupby("category").size().reset_index(name="count").sort_values("count", ascending=True)
        cat_counts["emoji"] = cat_counts["category"].map(CATEGORY_EMOJI)
        cat_counts["label"] = cat_counts["emoji"] + " " + cat_counts["category"]
        fig = px.bar(
            cat_counts, x="count", y="label", orientation="h",
            color="count", color_continuous_scale=["#dbeafe", "#3b82f6"],
            height=450,
            labels={"count": "Mekan Sayısı", "label": ""},
        )
        fig.update_layout(coloraxis_showscale=False, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        st.markdown("##### En Kültürel İlçeler (Top 10)")
        dist_counts = explore_df.groupby("district_name").size().reset_index(name="count").nlargest(10, "count")
        fig2 = px.bar(
            dist_counts.sort_values("count"), x="count", y="district_name", orientation="h",
            color="count", color_continuous_scale=["#fef3c7", "#f59e0b"],
            height=450,
            labels={"count": "Mekan Sayısı", "district_name": "İlçe"},
        )
        fig2.update_layout(coloraxis_showscale=False, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig2, use_container_width=True)

    # Insight
    top_dist = explore_df.groupby("district_name").size().idxmax()
    top_count = explore_df.groupby("district_name").size().max()
    total_with_wiki = len(explore_df[explore_df["wikipedia"].fillna("") != ""])
    ci1, ci2 = st.columns(2)
    with ci1:
        render_insight(
            "Kültür Başkenti",
            f"**{top_dist}** {top_count} kültürel mekanla İstanbul'un en zengin ilçesi. "
            f"Fatih + Beyoğlu + Kadıköy üçgeni tüm mekanların büyük çoğunluğunu barındırıyor.",
        )
    with ci2:
        render_insight(
            "Veri Zenginliği",
            f"Toplam {len(explore_df)} kültürel mekan, "
            f"{total_with_wiki} tanesi Wikipedia bağlantılı. "
            f"Veriler OpenStreetMap & Wikidata'dan gerçek zamanlı çekiliyor.",
        )

    # Veri tablosu
    with st.expander("Tüm veriyi gör"):
        show_df = explore_df[["district_name", "name", "category", "address", "opening_hours", "fee"]].copy()
        show_df.columns = ["İlçe", "Mekan", "Kategori", "Adres", "Açılış Saati", "Ücret"]
        st.dataframe(show_df, use_container_width=True, hide_index=True, height=400)


# ─── ANA RENDER ───

def tab_ibb_data():
    """IBB resmi kultur verilerini ozetler."""
    try:
        places_df = get_ibb_place_directory()
        events_df = get_ibb_cultural_events()
        theater_df = get_ibb_theater_stats()
    except Exception as exc:
        st.warning(f"IBB verileri yuklenemedi: {exc}")
        return

    if places_df.empty and events_df.empty and theater_df.empty:
        st.info("IBB tarafindan sunulan ek kultur verisi okunamadi.")
        return

    latest_year = int(events_df["year"].max()) if not events_df.empty else None
    latest_total = int(events_df[events_df["year"] == latest_year]["count"].sum()) if latest_year else 0
    total_theater_audience = int(theater_df["audience"].sum()) if "audience" in theater_df.columns else 0
    active_stage_count = int(theater_df["stage_name"].nunique()) if "stage_name" in theater_df.columns else 0

    mc1, mc2, mc3, mc4 = st.columns(4)
    mc1.metric("IBB Kutuphane", int((places_df["source"] == "Kutuphane").sum()) if not places_df.empty else 0)
    mc2.metric("IBB Muzesi", int((places_df["source"] == "IBB Muzesi").sum()) if not places_df.empty else 0)
    mc3.metric("Kultur Merkezi", int((places_df["source"] == "Kultur Merkezi").sum()) if not places_df.empty else 0)
    mc4.metric(f"{latest_year or 'Guncel'} Etkinlik", f"{latest_total:,}" if latest_total else f"{total_theater_audience:,}")

    st.markdown("##### Kurum Rehberi")
    if not places_df.empty:
        c1, c2 = st.columns([2, 2])
        with c1:
            source_options = ["Tumu"] + sorted(places_df["source"].unique().tolist())
            selected_source = st.selectbox("Kaynak", source_options, key="ibb_source")
        with c2:
            district_options = ["Tum Ilceler"] + sorted([d for d in places_df["district_name"].unique().tolist() if d])
            selected_district = st.selectbox("Ilce", district_options, key="ibb_district")

        filtered_places = places_df.copy()
        if selected_source != "Tumu":
            filtered_places = filtered_places[filtered_places["source"] == selected_source]
        if selected_district != "Tum Ilceler":
            filtered_places = filtered_places[filtered_places["district_name"] == selected_district]

        if filtered_places.empty:
            st.info("Secili filtrelerde IBB kurumu bulunamadi.")
        else:
            for _, row in filtered_places.head(24).iterrows():
                with st.container(border=True):
                    st.markdown(f"**{row.get('name', '')}**")
                    meta = []
                    if row.get("source"):
                        meta.append(row["source"])
                    if row.get("district_name"):
                        meta.append(row["district_name"])
                    if row.get("opening_year"):
                        meta.append(f"Acilis: {row['opening_year']}")
                    if row.get("child_unit"):
                        meta.append(f"Cocuk birimi: {row['child_unit']}")
                    if meta:
                        st.caption(" • ".join(meta))
                    if row.get("address"):
                        st.write(row["address"])
                    details = []
                    if row.get("opening_hours"):
                        details.append(f"Saat: {row['opening_hours']}")
                    if row.get("open_days"):
                        details.append(f"Gun: {row['open_days']}")
                    if row.get("phone"):
                        details.append(f"Tel: {row['phone']}")
                    if details:
                        st.caption(" • ".join(details))
    else:
        st.info("IBB kurum rehberi verisi okunamadi.")

    st.divider()
    chart_col, summary_col = st.columns([1.2, 0.8])

    with chart_col:
        st.markdown("##### Kultur Etkinlik Trendi")
        if events_df.empty:
            st.info("Kulturel etkinlik serisi okunamadi.")
        else:
            event_options = sorted(events_df["event_type"].unique().tolist())
            selected_event = st.selectbox("Etkinlik tipi", event_options, key="ibb_event_type")
            trend_df = events_df[events_df["event_type"] == selected_event].sort_values("year")
            fig = px.line(
                trend_df,
                x="year",
                y="count",
                markers=True,
                labels={"year": "Yil", "count": "Adet"},
                color_discrete_sequence=["#b45309"],
            )
            fig.update_layout(
                margin={"r": 0, "t": 20, "l": 0, "b": 0},
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
            )
            st.plotly_chart(fig, use_container_width=True)

    with summary_col:
        st.markdown("##### Sehir Tiyatrolari")
        if theater_df.empty or "play_name" not in theater_df.columns:
            st.info("Tiyatro istatistigi okunamadi.")
        else:
            play_summary = (
                theater_df.groupby("play_name", as_index=False)
                .agg(
                    total_audience=("total_audience", "max"),
                    avg_occupancy=("avg_occupancy", "mean"),
                )
                .sort_values("total_audience", ascending=False)
                .head(8)
            )
            stage_summary = (
                theater_df.groupby("stage_name", as_index=False)
                .agg(
                    audience=("audience", "sum"),
                    capacity=("capacity", "sum"),
                )
                .sort_values("audience", ascending=False)
                .head(8)
            )
            st.metric("Toplam seyirci", f"{total_theater_audience:,}")
            st.metric("Aktif sahne", active_stage_count)

            if not play_summary.empty:
                st.markdown("**En cok izlenen oyunlar**")
                st.dataframe(
                    play_summary.rename(columns={
                        "play_name": "Oyun",
                        "total_audience": "Seyirci",
                        "avg_occupancy": "Ortalama Doluluk",
                    }),
                    use_container_width=True,
                    hide_index=True,
                    height=260,
                )
            if not stage_summary.empty:
                st.markdown("**En yogun sahneler**")
                st.dataframe(
                    stage_summary.rename(columns={
                        "stage_name": "Sahne",
                        "audience": "Seyirci",
                        "capacity": "Kapasite",
                    }),
                    use_container_width=True,
                    hide_index=True,
                    height=260,
                )


def render():
    render_hero(
        "🏛️ İstanbul Kültür Rehberi",
        "Müze, galeri, tarihi mekanlar, tiyatro, restoran — İstanbul'u keşfet"
    )

    st.markdown(
        """
        <div class="feature-band">
            <div class="feature-chip">
                <strong>Rota Kur</strong>
                <span>OSM kesfi ile IBB resmi kurum verisini ayni akista oku, ilce bazli karar ver.</span>
            </div>
            <div class="feature-chip">
                <strong>Kultur Nabzi</strong>
                <span>Etkinlik trendleri ve sehir tiyatrolari doluluk verisiyle nerede hareket oldugunu yakala.</span>
            </div>
            <div class="feature-chip">
                <strong>Gununu Planla</strong>
                <span>Mekan, yakin yemek noktasi ve resmi kurum saatlerini tek ekranda eslestir.</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if "favorites" not in st.session_state:
        st.session_state["favorites"] = set()

    try:
        df = get_cultural_places()
    except Exception as e:
        st.error(f"Veritabanı hatası: {e}")
        return

    if df.empty:
        st.warning("Henüz kültürel mekan verisi yok.")
        return

    try:
        restaurants_df = get_restaurants()
    except Exception:
        restaurants_df = None

    # Üst metrikler
    explore_df = df[~df["category"].isin(["İbadet Yeri", "Park/Bahçe"])]
    mc1, mc2, mc3, mc4, mc5 = st.columns(5)
    mc1.metric("Kültürel Mekan", len(explore_df))
    mc2.metric("Müze", len(df[df["category"] == "Müze"]))
    mc3.metric("Tarihi Yer", len(df[df["category"].isin(["Tarihi Yapı", "Kale/Saray", "Tarihi Kalıntı", "Arkeolojik Alan"])]))
    mc4.metric("Restoran & Kafe", len(restaurants_df) if restaurants_df is not None else 0)
    mc5.metric("❤️ Favorilerim", len(st.session_state.get("favorites", set())))

    # Favoriler
    favs = st.session_state.get("favorites", set())
    if favs:
        with st.expander(f"❤️ Favorilerim ({len(favs)})", expanded=False):
            fav_df = df[df["name"].isin(favs)]
            for _, row in fav_df.iterrows():
                emoji = CATEGORY_EMOJI.get(row["category"], "📍")
                fc1, fc2, fc3 = st.columns([3, 2, 1])
                fc1.markdown(f"**{emoji} {row['name']}**")
                fc2.caption(f"📍 {row['district_name']}")
                fc3.markdown(f"[🗺️ Maps]({gmaps_url(row.get('lat'), row.get('lon'), row['name'])})")

    # Tab navigasyonu
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "🗺️ Keşfet",
        "📅 Gün Planla",
        "🍽️ Yeme-İçme",
        "📊 İstatistikler",
        "IBB Katmani",
    ])

    with tab1:
        tab_explore(df, restaurants_df)
    with tab2:
        tab_day_plan(df, restaurants_df)
    with tab3:
        tab_food(restaurants_df)
    with tab4:
        tab_stats(df)
    with tab5:
        tab_ibb_data()

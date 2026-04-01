"""Dashboard CSS ve stil yardimcilari."""
import streamlit as st


def inject_css():
    """Ana CSS stillerini enjekte eder."""
    st.markdown(
        """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&family=Fraunces:opsz,wght@9..144,600;9..144,700&display=swap');

    :root {
        --bg-main: #f4efe6;
        --bg-wash: #fbf8f2;
        --bg-card: rgba(255, 252, 247, 0.88);
        --ink-strong: #201a17;
        --ink-mid: #6c6158;
        --line-soft: rgba(114, 93, 75, 0.16);
        --accent: #b45309;
        --accent-deep: #7c2d12;
        --success: #0f766e;
    }

    .stApp {
        font-family: 'Manrope', sans-serif;
        color: var(--ink-strong);
        background:
            radial-gradient(circle at top left, rgba(180, 83, 9, 0.12), transparent 28%),
            radial-gradient(circle at top right, rgba(15, 118, 110, 0.10), transparent 24%),
            linear-gradient(180deg, var(--bg-main) 0%, var(--bg-wash) 100%);
    }

    h1, h2, h3 {
        font-family: 'Fraunces', serif !important;
        letter-spacing: -0.02em;
        color: var(--ink-strong);
    }

    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    section[data-testid="stSidebar"] {
        background:
            radial-gradient(circle at top, rgba(251, 191, 36, 0.10), transparent 28%),
            linear-gradient(180deg, #1f1815 0%, #2d221d 100%);
        border-right: 1px solid rgba(255, 255, 255, 0.06);
    }

    section[data-testid="stSidebar"] .stMarkdown p,
    section[data-testid="stSidebar"] .stMarkdown li,
    section[data-testid="stSidebar"] .stRadio label {
        color: #f1e8de !important;
    }

    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2 {
        color: #fff7ed !important;
    }

    section[data-testid="stSidebar"] [data-testid="stRadio"] label {
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 0.55rem 0.7rem;
        background: rgba(255, 255, 255, 0.03);
    }

    .hero-card {
        position: relative;
        overflow: hidden;
        background:
            radial-gradient(circle at top right, rgba(255, 255, 255, 0.22), transparent 22%),
            linear-gradient(135deg, #8a3b12 0%, #c26a1b 48%, #d6a13b 100%);
        border-radius: 24px;
        padding: 2.2rem 2.5rem;
        color: white;
        margin-bottom: 1.4rem;
        box-shadow: 0 18px 40px rgba(124, 45, 18, 0.18);
        border: 1px solid rgba(255, 255, 255, 0.15);
    }

    .hero-card::after {
        content: "";
        position: absolute;
        inset: auto -6% -28% auto;
        width: 240px;
        height: 240px;
        border-radius: 999px;
        background: rgba(255, 255, 255, 0.10);
    }

    .hero-card h1 {
        font-family: 'Fraunces', serif !important;
        font-size: 2.45rem;
        font-weight: 700;
        margin-bottom: 0.5rem;
        color: white !important;
    }

    .hero-card p {
        font-size: 1.1rem;
        max-width: 760px;
        opacity: 0.95;
        color: #fff5ea;
    }

    .score-card {
        border-radius: 18px;
        padding: 1.2rem 1.5rem;
        text-align: center;
        border: 1px solid var(--line-soft);
        background: var(--bg-card);
        backdrop-filter: blur(8px);
        box-shadow: 0 10px 24px rgba(32, 26, 23, 0.05);
        transition: transform 0.2s, box-shadow 0.2s;
    }

    .score-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 14px 28px rgba(32, 26, 23, 0.08);
    }

    .score-card .score-value {
        font-size: 2rem;
        font-weight: 800;
    }

    .score-card .score-label {
        font-size: 0.85rem;
        color: var(--ink-mid);
        margin-top: 0.25rem;
    }

    .score-card .score-sub {
        font-size: 0.75rem;
        color: #9f8f81;
    }

    .score-high { border-left: 4px solid #0f766e; }
    .score-mid { border-left: 4px solid #d97706; }
    .score-low { border-left: 4px solid #b91c1c; }

    .insight-box {
        background: linear-gradient(135deg, #fff8ee 0%, #f8ead4 100%);
        border-left: 4px solid var(--accent);
        border-radius: 16px;
        padding: 1rem 1.15rem;
        margin: 1rem 0;
        border: 1px solid rgba(180, 83, 9, 0.12);
    }

    .insight-box .insight-title {
        font-weight: 600;
        color: var(--accent-deep);
        margin-bottom: 0.3rem;
    }

    .insight-box .insight-text {
        color: #7c5d43;
        font-size: 0.95rem;
    }

    .insight-box-warn {
        background: linear-gradient(135deg, #fff7ed 0%, #fee2c6 100%);
        border-left: 4px solid #c2410c;
        border-radius: 16px;
        padding: 1rem 1.15rem;
        margin: 1rem 0;
        border: 1px solid rgba(194, 65, 12, 0.14);
    }

    .insight-box-warn .insight-title { color: #7c2d12; }
    .insight-box-warn .insight-text { color: #9a3412; }

    [data-testid="stMetric"] {
        border-radius: 18px;
        padding: 0.95rem 1rem;
        border: 1px solid var(--line-soft);
        background: var(--bg-card);
        box-shadow: 0 8px 20px rgba(32, 26, 23, 0.05);
    }

    .streamlit-expanderHeader {
        font-weight: 600;
    }

    [data-testid="stExpander"] {
        border-radius: 16px;
        border: 1px solid var(--line-soft);
        background: rgba(255, 255, 255, 0.45);
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 0.45rem;
        padding: 0.25rem;
        background: rgba(255, 255, 255, 0.55);
        border-radius: 16px;
        border: 1px solid var(--line-soft);
    }

    .stTabs [data-baseweb="tab"] {
        border-radius: 12px;
        height: 44px;
        padding: 0 1rem;
        color: var(--ink-mid);
    }

    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #fff7ed 0%, #f6e7cf 100%) !important;
        color: var(--accent-deep) !important;
        border: 1px solid rgba(180, 83, 9, 0.18) !important;
    }

    .stButton > button, .stDownloadButton > button {
        border-radius: 999px;
        border: 1px solid rgba(180, 83, 9, 0.18);
        background: linear-gradient(135deg, #fff7ed 0%, #f6e7cf 100%);
        color: var(--accent-deep);
        font-weight: 700;
    }

    .stButton > button:hover, .stDownloadButton > button:hover {
        border-color: rgba(180, 83, 9, 0.30);
        color: #5b2110;
    }

    div[data-baseweb="select"] > div,
    .stTextInput > div > div > input {
        border-radius: 14px !important;
        border-color: var(--line-soft) !important;
        background: rgba(255, 255, 255, 0.70) !important;
    }

    [data-testid="stDataFrame"], .stTable {
        border-radius: 18px;
        overflow: hidden;
        border: 1px solid var(--line-soft);
        background: rgba(255, 255, 255, 0.65);
    }

    .stPlotlyChart {
        border-radius: 18px;
        border: 1px solid rgba(114, 93, 75, 0.10);
        background: rgba(255, 255, 255, 0.46);
        padding: 0.35rem;
    }

    .feature-band {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 0.9rem;
        margin: 0.25rem 0 1.25rem 0;
    }

    .feature-chip {
        padding: 1rem 1.05rem;
        border-radius: 18px;
        background: linear-gradient(135deg, rgba(255, 248, 238, 0.92), rgba(246, 231, 207, 0.88));
        border: 1px solid rgba(180, 83, 9, 0.14);
        box-shadow: 0 10px 24px rgba(32, 26, 23, 0.05);
    }

    .feature-chip strong {
        display: block;
        margin-bottom: 0.3rem;
        color: var(--accent-deep);
    }

    .feature-chip span {
        color: var(--ink-mid);
        font-size: 0.92rem;
        line-height: 1.45;
    }

    @media (max-width: 900px) {
        .hero-card {
            padding: 1.5rem 1.35rem;
            border-radius: 20px;
        }

        .hero-card h1 {
            font-size: 1.9rem;
        }

        .feature-band {
            grid-template-columns: 1fr;
        }
    }
    </style>
    """,
        unsafe_allow_html=True,
    )


def score_color(score: float) -> str:
    """Skora gore CSS sinifi doner."""
    if score >= 60:
        return "score-high"
    if score >= 35:
        return "score-mid"
    return "score-low"


def score_color_hex(score: float) -> str:
    """Skora gore renk hex'i doner."""
    if score >= 60:
        return "#0f766e"
    if score >= 35:
        return "#d97706"
    return "#b91c1c"


def render_score_card(label: str, value: float, sub: str = ""):
    """Ozel skor karti render eder."""
    css_class = score_color(value)
    color = score_color_hex(value)
    sub_html = f'<div class="score-sub">{sub}</div>' if sub else ""
    st.markdown(
        f"""
    <div class="score-card {css_class}">
        <div class="score-value" style="color: {color}">{value:.1f}</div>
        <div class="score-label">{label}</div>
        {sub_html}
    </div>
    """,
        unsafe_allow_html=True,
    )


def render_insight(title: str, text: str, warn: bool = False):
    """Insight kutusu render eder."""
    box_class = "insight-box-warn" if warn else "insight-box"
    st.markdown(
        f"""
    <div class="{box_class}">
        <div class="insight-title">{title}</div>
        <div class="insight-text">{text}</div>
    </div>
    """,
        unsafe_allow_html=True,
    )


def render_hero(title: str, subtitle: str):
    """Hero banner render eder."""
    st.markdown(
        f"""
    <div class="hero-card">
        <h1>{title}</h1>
        <p>{subtitle}</p>
    </div>
    """,
        unsafe_allow_html=True,
    )

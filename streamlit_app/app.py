"""
app.py
------
Point d'entrée principal — Suivi Impact Climatique Madagascar
Mode sombre premium, logo aligné avec le titre, sans emojis.

Lancer avec :
    streamlit run streamlit_app/app.py
"""

import streamlit as st
from elasticsearch import Elasticsearch
from dotenv import load_dotenv
import os

st.set_page_config(
    page_title="Suivi Climatique Madagascar",
    page_icon="assets/logo.png",
    layout="wide",
    initial_sidebar_state="expanded",
)

load_dotenv()

ES_HOST    = os.getenv("HOSTS", "https://my-elasticsearch-project-c63487.es.us-central1.gcp.elastic.cloud:443")
ES_API_KEY = os.getenv("ES_API_KEY")
ES_INDEX   = os.getenv("ES_INDEX", "suivi_climatique")

logo_path = os.path.join(os.path.dirname(__file__), "assets", "logo.png")

# ── CSS mode sombre premium ───────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Sans:wght@300;400;500&display=swap');

/* ── Reset global ── */
*, *::before, *::after { box-sizing: border-box; }

html, body, .stApp,
[data-testid="stAppViewContainer"],
[data-testid="stMainBlockContainer"],
.main .block-container {
    background-color: #080c10 !important;
    color: #c9d1d9 !important;
    font-family: 'DM Sans', sans-serif !important;
}

[data-testid="stHeader"] {
    background-color: #080c10 !important;
    border-bottom: 1px solid #161d27 !important;
}

/* ── Sidebar ── */
section[data-testid="stSidebar"] {
    background: #0d1117 !important;
    border-right: 1px solid #161d27 !important;
}
section[data-testid="stSidebar"] > div { padding-top: 1.5rem !important; }
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] .stMarkdown { color: #8b949e !important; }
section[data-testid="stSidebar"] h3 { color: #e6edf3 !important; font-family: 'Syne', sans-serif !important; }

/* ── Sidebar nav links ── */
a[data-testid="stPageLink-NavLink"] {
    background: transparent !important;
    border-radius: 6px !important;
    padding: 0.4rem 0.8rem !important;
    color: #8b949e !important;
    font-size: 0.88rem !important;
    transition: all 0.2s ease !important;
    border-left: 2px solid transparent !important;
}
a[data-testid="stPageLink-NavLink"]:hover {
    background: #161d27 !important;
    color: #58a6ff !important;
    border-left: 2px solid #58a6ff !important;
}
a[data-testid="stPageLink-NavLink"][aria-current="page"] {
    background: #111827 !important;
    color: #58a6ff !important;
    border-left: 2px solid #58a6ff !important;
    font-weight: 600 !important;
}

/* ── Bandeau hero ── */
.hero-banner {
    background: linear-gradient(135deg, #0d1117 0%, #0f1923 40%, #0a1628 100%);
    border: 1px solid #1c2a3a;
    border-radius: 14px;
    padding: 2rem 2.5rem;
    margin-bottom: 2rem;
    position: relative;
    overflow: hidden;
}
.hero-banner::before {
    content: '';
    position: absolute;
    top: -60px; right: -60px;
    width: 220px; height: 220px;
    background: radial-gradient(circle, rgba(31,111,235,0.12) 0%, transparent 70%);
    border-radius: 50%;
}
.hero-inner {
    display: flex;
    align-items: center;
    gap: 1.5rem;
}
.hero-logo {
    width: 72px;
    height: 72px;
    border-radius: 12px;
    object-fit: contain;
    background: #111827;
    border: 1px solid #1c2a3a;
    padding: 8px;
    flex-shrink: 0;
}
.hero-logo-placeholder {
    width: 80px;
    height: 80px;
    border-radius: 12px;
    background: linear-gradient(135deg, #111827, #1c2a3a);
    border: 1px solid #2d3748;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    font-size: 1.8rem;
}
.hero-text { flex: 1; }
.hero-title {
    font-family: 'Syne', sans-serif !important;
    font-size: 1.75rem !important;
    font-weight: 800 !important;
    color: #e6edf3 !important;
    letter-spacing: -0.5px;
    margin: 0 0 0.3rem 0 !important;
    line-height: 1.2 !important;
}
.hero-subtitle {
    font-size: 0.92rem !important;
    color: #58a6ff !important;
    font-weight: 400 !important;
    margin: 0 !important;
    letter-spacing: 0.3px;
}
.hero-badge {
    background: rgba(31,111,235,0.12);
    border: 1px solid rgba(88,166,255,0.2);
    border-radius: 20px;
    padding: 0.25rem 0.8rem;
    font-size: 0.75rem;
    color: #58a6ff;
    font-weight: 500;
    margin-top: 0.5rem;
    display: inline-block;
}

/* ── Divider ── */
.divider {
    height: 1px;
    background: linear-gradient(90deg, transparent, #1c2a3a 30%, #1c2a3a 70%, transparent);
    margin: 1.5rem 0;
}

/* ── KPI cards ── */
div[data-testid="metric-container"] {
    background: #0d1117 !important;
    border: 1px solid #1c2a3a !important;
    border-radius: 10px !important;
    padding: 1rem 1.2rem !important;
    transition: border-color 0.2s ease !important;
}
div[data-testid="metric-container"]:hover {
    border-color: #58a6ff !important;
}
div[data-testid="metric-container"] label {
    color: #8b949e !important;
    font-size: 0.78rem !important;
    font-weight: 600 !important;
    text-transform: uppercase !important;
    letter-spacing: 0.8px !important;
    font-family: 'DM Sans', sans-serif !important;
}
div[data-testid="metric-container"] [data-testid="stMetricValue"] {
    color: #e6edf3 !important;
    font-family: 'Syne', sans-serif !important;
    font-size: 1.6rem !important;
    font-weight: 700 !important;
}

/* ── Section titre ── */
.section-title {
    font-family: 'Syne', sans-serif;
    font-size: 1rem;
    font-weight: 700;
    color: #e6edf3;
    text-transform: uppercase;
    letter-spacing: 1.5px;
    margin: 0 0 1rem 0;
    display: flex;
    align-items: center;
    gap: 0.5rem;
}
.section-title::after {
    content: '';
    flex: 1;
    height: 1px;
    background: #1c2a3a;
    margin-left: 0.5rem;
}

/* ── Page cards ── */
.page-card {
    background: #0d1117;
    border: 1px solid #1c2a3a;
    border-radius: 12px;
    padding: 1.4rem 1.6rem;
    margin-bottom: 1rem;
    transition: all 0.25s ease;
    position: relative;
    overflow: hidden;
    min-height: 160px;
}
.page-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0;
    width: 3px; height: 100%;
    background: #1c2a3a;
    transition: background 0.25s ease;
}
.page-card:hover { border-color: #2d3f55; }
.page-card:hover::before { background: #58a6ff; }
.page-card-title {
    font-family: 'Syne', sans-serif;
    font-size: 1rem;
    font-weight: 700;
    color: #e6edf3;
    margin: 0 0 0.5rem 0;
}
.page-card-desc {
    font-size: 0.85rem;
    color: #8b949e;
    line-height: 1.55;
    margin: 0 0 1rem 0;
}
.page-card-tag {
    display: inline-block;
    background: rgba(31,111,235,0.1);
    border: 1px solid rgba(88,166,255,0.2);
    border-radius: 4px;
    padding: 0.15rem 0.5rem;
    font-size: 0.7rem;
    color: #58a6ff;
    font-weight: 500;
    margin-bottom: 0.8rem;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

/* ── Boutons ── */
div[data-testid="stButton"] > button {
    background: #161d27 !important;
    color: #e6edf3 !important;
    border: 1px solid #1c2a3a !important;
    border-radius: 8px !important;
    font-family: 'DM Sans', sans-serif !important;
    font-weight: 500 !important;
    font-size: 0.85rem !important;
    transition: all 0.2s ease !important;
}
div[data-testid="stButton"] > button:hover {
    background: #1c2a3a !important;
    border-color: #58a6ff !important;
    color: #58a6ff !important;
}

/* ── Status badges ── */
.status-ok {
    display: inline-flex; align-items: center; gap: 6px;
    background: rgba(35,134,54,0.15);
    border: 1px solid rgba(63,185,80,0.3);
    border-radius: 6px;
    padding: 0.3rem 0.7rem;
    font-size: 0.8rem;
    color: #3fb950;
    font-weight: 500;
}
.status-err {
    display: inline-flex; align-items: center; gap: 6px;
    background: rgba(248,81,73,0.12);
    border: 1px solid rgba(248,81,73,0.3);
    border-radius: 6px;
    padding: 0.3rem 0.7rem;
    font-size: 0.8rem;
    color: #f85149;
    font-weight: 500;
}
.dot { width: 7px; height: 7px; border-radius: 50%; }
.dot-ok  { background: #3fb950; }
.dot-err { background: #f85149; }

/* ── Footer ── */
.footer-bar {
    background: #0d1117;
    border: 1px solid #161d27;
    border-radius: 8px;
    padding: 0.7rem 1.2rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-top: 2rem;
}
.footer-bar span { color: #484f58; font-size: 0.78rem; }

/* ── Masquer menu hamburger ── */
#MainMenu, footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

# ── Connexion ES ──────────────────────────────────────────────────────────────
@st.cache_resource
def get_es_client():
    if ES_API_KEY:
        client = Elasticsearch(ES_HOST, api_key=ES_API_KEY)
    else:
        client = Elasticsearch(ES_HOST)
    return client.options(request_timeout=30)

@st.cache_data(ttl=60)
def test_connexion():
    try:
        es = get_es_client()
        info  = es.info()
        count = es.count(index=ES_INDEX)["count"]
        return {"ok": True, "version": info["version"]["number"],
                "cluster": info["cluster_name"], "docs": count}
    except Exception as e:
        return {"ok": False, "error": str(e)}

conn = test_connexion()

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.image(
        "https://upload.wikimedia.org/wikipedia/commons/b/bc/Flag_of_Madagascar.svg",
        width=72
    )
    st.markdown("### Climatique MG")
    st.caption("Suivi Impact Climatique & Agriculture")
    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

    if conn["ok"]:
        st.markdown(
            f'<div class="status-ok"><div class="dot dot-ok"></div>'
            f'Elasticsearch {conn["version"]}</div>',
            unsafe_allow_html=True
        )
        st.caption(f'Index : `{ES_INDEX}`')
        st.caption(f'Documents : **{conn["docs"]:,}**')
    else:
        st.markdown(
            '<div class="status-err"><div class="dot dot-err"></div>Connexion échouée</div>',
            unsafe_allow_html=True
        )
        st.caption(conn.get("error", ""))

    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
    st.markdown("### Navigation")

    st.page_link("app.py",                      label="Accueil")
    st.page_link("pages/recherche.py",           label="Recherche")
    st.page_link("pages/analyse_climatique.py",  label="Analyse climatique")
    st.page_link("pages/analyse_agricole.py",    label="Analyse agricole")
    st.page_link("pages/cartographie.py",        label="Cartographie")

    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
    st.caption("Projet IA & Big Data — IESEG")

# ── Hero banner : logo aligné avec le titre ───────────────────────────────────
if os.path.exists(logo_path):
    import base64
    with open(logo_path, "rb") as f:
        logo_b64 = base64.b64encode(f.read()).decode()
    logo_html = f'<img src="data:image/png;base64,{logo_b64}" class="hero-logo" />'
else:
    logo_html = '<div class="hero-logo-placeholder">M</div>'

st.markdown(f"""
<div class="hero-banner">
    <div class="hero-inner">
        {logo_html}
        <div class="hero-text">
            <div class="hero-title">Suivi Impact Climatique et Données Agricoles</div>
            <div class="hero-subtitle">Madagascar — Système de recherche multi-critères</div>
            <span class="hero-badge">IA & Big Data</span>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# ── KPI cards ─────────────────────────────────────────────────────────────────
if conn["ok"]:
    @st.cache_data(ttl=300)
    def get_kpis():
        es = get_es_client()
        agg = es.search(index=ES_INDEX, body={
            "size": 0,
            "aggs": {
                "nb_regions":  {"cardinality": {"field": "region"}},
                "nb_cultures": {"cardinality": {"field": "culture"}},
                "temp_moy":    {"avg": {"field": "temperature_moy_c"}},
                "stress_moy":  {"avg": {"field": "stress_hydrique"}},
            }
        })
        a = agg["aggregations"]
        return {
            "regions":  a["nb_regions"]["value"],
            "cultures": a["nb_cultures"]["value"],
            "temp":     round(a["temp_moy"]["value"] or 0, 1),
            "stress":   round(a["stress_moy"]["value"] or 0, 2),
        }

    kpi = get_kpis()
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Régions",           kpi["regions"])
    col2.metric("Cultures",          kpi["cultures"])
    col3.metric("Température moy.",  f"{kpi['temp']} °C")
    col4.metric("Stress hydrique",   kpi["stress"])

st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

# ── Pages disponibles ─────────────────────────────────────────────────────────
st.markdown('<div class="section-title">Pages disponibles</div>', unsafe_allow_html=True)

c1, c2 = st.columns(2)

with c1:
    st.markdown("""
    <div class="page-card">
        <div class="page-card-tag">Elasticsearch</div>
        <div class="page-card-title">Recherche multi-critères</div>
        <div class="page-card-desc">
            Recherche combinée par culture, température, prix, région
            et stress biométrique. Résultats classés par pertinence Elasticsearch.
        </div>
    </div>
    """, unsafe_allow_html=True)
    if st.button("Ouvrir la recherche", key="btn_recherche", use_container_width=True):
        st.switch_page("pages/recherche.py")

    st.markdown("""
    <div class="page-card">
        <div class="page-card-tag">Climatologie</div>
        <div class="page-card-title">Analyse climatique</div>
        <div class="page-card-desc">
            Evolution des températures, précipitations et indice
            de sécheresse par région et par période.
        </div>
    </div>
    """, unsafe_allow_html=True)
    if st.button("Voir l'analyse climatique", key="btn_clim", use_container_width=True):
        st.switch_page("pages/analyse_climatique.py")

with c2:
    st.markdown("""
    <div class="page-card">
        <div class="page-card-tag">Agriculture</div>
        <div class="page-card-title">Analyse agricole</div>
        <div class="page-card-desc">
            Distribution des prix, rendements, biomasse et stress
            hydrique / thermique par culture et région.
        </div>
    </div>
    """, unsafe_allow_html=True)
    if st.button("Voir l'analyse agricole", key="btn_agri", use_container_width=True):
        st.switch_page("pages/analyse_agricole.py")

    st.markdown("""
    <div class="page-card">
        <div class="page-card-tag">Géographie</div>
        <div class="page-card-title">Cartographie</div>
        <div class="page-card-desc">
            Carte interactive des zones à forte variation climatique.
            Visualisation par région et indice de vulnérabilité.
        </div>
    </div>
    """, unsafe_allow_html=True)
    if st.button("Voir la cartographie", key="btn_carto", use_container_width=True):
        st.switch_page("pages/cartographie.py")

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown(f"""
<div class="footer-bar">
    <span>Index Elasticsearch : {ES_INDEX}</span>
    <span>Données : FAO + Météo Madagascar</span>
    <span>Projet IA & Big Data — IESEG</span>
</div>
""", unsafe_allow_html=True)
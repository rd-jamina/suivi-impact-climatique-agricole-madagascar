"""
pages/recherche.py — filtres essentiels uniquement
Conservés : culture, region, zone_climatique, trimestre, annee,
            temperature, precipitation, stress_h, stress_t, vulnerabilite,
            prix, rendement
Supprimés  : zone_agro, type_sol, qualite_grain, presence_marche,
             altitude, humidite, stade_phenologique
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from es_client.search import get_es_client, ES_INDEX

st.set_page_config(page_title="Recherche", layout="wide")

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@600;700;800&family=DM+Sans:wght@300;400;500&display=swap');

html, body, .stApp, [data-testid="stAppViewContainer"],
[data-testid="stMainBlockContainer"], .main .block-container {
    background-color: #080c10 !important;
    color: #c9d1d9 !important;
    font-family: 'DM Sans', sans-serif !important;
}
[data-testid="stHeader"] { background-color: #080c10 !important; border-bottom: 1px solid #161d27 !important; }
section[data-testid="stSidebar"] { background: #0d1117 !important; border-right: 1px solid #161d27 !important; }

.page-header {
    background: linear-gradient(135deg, #0d1117 0%, #0f1923 100%);
    border: 1px solid #1c2a3a; border-radius: 12px;
    padding: 1.4rem 2rem; margin-bottom: 1.5rem;
}
.page-header h1 { font-family: 'Syne', sans-serif; font-size: 1.6rem; font-weight: 800; color: #e6edf3; margin: 0 0 0.3rem 0; }
.page-header p  { color: #58a6ff; font-size: 0.88rem; margin: 0; }

.filter-box {
    background: #0d1117; border: 1px solid #1c2a3a;
    border-radius: 10px; padding: 1.2rem 1.4rem; margin-bottom: 1.4rem;
}
.filter-label {
    font-size: 0.72rem; font-weight: 700; text-transform: uppercase;
    letter-spacing: 1px; color: #58a6ff; margin: 0.8rem 0 0.4rem 0;
}
.badge {
    display: inline-block; background: #1f6feb; color: #e8f4ff;
    border-radius: 10px; padding: 2px 10px; font-size: 0.76rem;
    font-weight: 700; margin-left: 8px; vertical-align: middle;
}

div[data-testid="metric-container"] {
    background: #0d1117 !important; border: 1px solid #1c2a3a !important;
    border-radius: 10px !important; padding: 0.8rem 1rem !important;
    transition: border-color 0.2s !important;
}
div[data-testid="metric-container"]:hover { border-color: #58a6ff !important; }
div[data-testid="metric-container"] label {
    color: #8b949e !important; font-size: 0.72rem !important;
    font-weight: 700 !important; text-transform: uppercase !important; letter-spacing: 0.8px !important;
}
div[data-testid="metric-container"] [data-testid="stMetricValue"] {
    color: #e6edf3 !important; font-family: 'Syne', sans-serif !important; font-weight: 700 !important;
}

div[data-testid="stButton"] > button {
    background: #161d27 !important; color: #e6edf3 !important;
    border: 1px solid #1c2a3a !important; border-radius: 8px !important;
    font-weight: 600 !important; transition: all 0.2s !important;
}
div[data-testid="stButton"] > button:hover { border-color: #58a6ff !important; color: #58a6ff !important; }

button[data-baseweb="tab"] {
    background: transparent !important; color: #8b949e !important;
    border-bottom: 2px solid #1c2a3a !important; font-weight: 500 !important;
}
button[data-baseweb="tab"][aria-selected="true"] {
    color: #58a6ff !important; border-bottom: 2px solid #58a6ff !important;
}

[data-testid="stDataFrame"] { background: #0d1117 !important; border: 1px solid #1c2a3a !important; border-radius: 8px !important; }
[data-testid="stDataFrame"] th { background: #161d27 !important; color: #58a6ff !important; }
[data-testid="stExpander"] { background: #0d1117 !important; border: 1px solid #1c2a3a !important; border-radius: 8px !important; }
[data-testid="stInfo"]    { background: #071520 !important; border-left: 4px solid #58a6ff; }
[data-testid="stWarning"] { background: #1a1400 !important; border-left: 4px solid #e3b341; }
[data-testid="stDownloadButton"] > button {
    background: #0d1117 !important; color: #58a6ff !important;
    border: 1px solid #1c2a3a !important; border-radius: 8px !important;
}
[data-testid="stMultiSelect"] span[data-baseweb="tag"] {
    background: #1f6feb !important; color: #e8f4ff !important; border-radius: 4px !important;
}
hr { border-color: #1c2a3a !important; }
#MainMenu, footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="page-header">
    <h1>Recherche multi-critères</h1>
    <p>Combinez culture, région, indicateurs climatiques et agricoles — résultats classés par pertinence Elasticsearch</p>
</div>
""", unsafe_allow_html=True)

# ── Connexion ─────────────────────────────────────────────────────────────────
try:
    es = get_es_client()
except Exception as e:
    st.error(f"Connexion Elasticsearch impossible : {e}")
    st.stop()

# ── Options dynamiques ────────────────────────────────────────────────────────
@st.cache_data(ttl=300)
def get_options():
    total = es.count(index=ES_INDEX)["count"]
    resp  = es.search(index=ES_INDEX, size=0, aggs={
        "cultures":  {"terms": {"field": "culture",               "size": 50}},
        "regions":   {"terms": {"field": "region",                "size": 50}},
        "zones":     {"terms": {"field": "type_zone_climatique",  "size": 20}},
        "trimestres":{"terms": {"field": "trimestre",             "size": 4}},
        "annees":    {"terms": {"field": "annee",                 "size": 20, "order": {"_key": "desc"}}},
        "temp_min":  {"min":   {"field": "temperature_moy_c"}},
        "temp_max":  {"max":   {"field": "temperature_moy_c"}},
        "prec_min":  {"min":   {"field": "precipitation_mm"}},
        "prec_max":  {"max":   {"field": "precipitation_mm"}},
        "prix_min":  {"min":   {"field": "prix_producteur_ariary_kg"}},
        "prix_max":  {"max":   {"field": "prix_producteur_ariary_kg"}},
        "sh_min":    {"min":   {"field": "stress_hydrique"}},
        "sh_max":    {"max":   {"field": "stress_hydrique"}},
        "st_min":    {"min":   {"field": "stress_thermique"}},
        "st_max":    {"max":   {"field": "stress_thermique"}},
        "rdt_min":   {"min":   {"field": "rendement_kg_ha"}},
        "rdt_max":   {"max":   {"field": "rendement_kg_ha"}},
        "vuln_min":  {"min":   {"field": "indice_vulnerabilite_climatique"}},
        "vuln_max":  {"max":   {"field": "indice_vulnerabilite_climatique"}},
    })
    a = resp["aggregations"]
    bk = lambda k: sorted([b["key"] for b in a[k]["buckets"]])
    vf = lambda k, d: round(float(a[k]["value"] or d), 2)
    vi = lambda k, d: int(a[k]["value"] or d)
    return {
        "total":     total,
        "cultures":  bk("cultures"),
        "regions":   bk("regions"),
        "zones":     bk("zones"),
        "trimestres":bk("trimestres"),
        "annees":    sorted([b["key"] for b in a["annees"]["buckets"]], reverse=True),
        "T_MIN": vf("temp_min", 0),   "T_MAX": vf("temp_max", 45),
        "P_MIN": vi("prec_min", 0),   "P_MAX": vi("prec_max", 600),
        "X_MIN": vi("prix_min", 0),   "X_MAX": vi("prix_max", 15000),
        "SH_MIN":vf("sh_min",  0),    "SH_MAX":vf("sh_max",  1),
        "ST_MIN":vf("st_min",  0),    "ST_MAX":vf("st_max",  1),
        "R_MIN": vi("rdt_min", 0),    "R_MAX": vi("rdt_max", 10000),
        "V_MIN": vf("vuln_min",0),    "V_MAX": vf("vuln_max",1),
    }

try:
    OPT = get_options()
except Exception as e:
    st.error(f"Erreur options : {e}")
    st.stop()

# ── KPI globaux ───────────────────────────────────────────────────────────────
c1, c2, c3, c4 = st.columns(4)
c1.metric("Documents indexés", f"{OPT['total']:,}")
c2.metric("Cultures",          len(OPT["cultures"]))
c3.metric("Régions",           len(OPT["regions"]))
c4.metric("Zones climatiques", len(OPT["zones"]))
st.markdown("---")

# ── Defaults session state ────────────────────────────────────────────────────
DEFAULTS = dict(
    r_cultures  = [],
    r_regions   = [],
    r_zones     = [],
    r_trimestres= [],
    r_annees    = [],
    r_temp      = (OPT["T_MIN"], OPT["T_MAX"]),
    r_precip    = (OPT["P_MIN"], OPT["P_MAX"]),
    r_stress_h  = (OPT["SH_MIN"], OPT["SH_MAX"]),
    r_stress_t  = (OPT["ST_MIN"], OPT["ST_MAX"]),
    r_vuln      = (OPT["V_MIN"],  OPT["V_MAX"]),
    r_prix      = (OPT["X_MIN"], OPT["X_MAX"]),
    r_rendement = (OPT["R_MIN"], OPT["R_MAX"]),
    r_taille    = 50,
)
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ── Panneau filtres ───────────────────────────────────────────────────────────
# Badge filtres actifs
n_active = sum(1 for k in ["r_cultures","r_regions","r_zones","r_trimestres","r_annees"]
               if st.session_state.get(k))
badge = f'<span class="badge">{n_active} actif(s)</span>' if n_active else ""

st.markdown('<div class="filter-box">', unsafe_allow_html=True)
st.markdown(f'<div class="filter-label">Filtres de recherche {badge}</div>', unsafe_allow_html=True)

# Section 1 : Catégoriels
st.markdown('<div class="filter-label">Cultures & Géographie</div>', unsafe_allow_html=True)
f1, f2, f3, f4, f5 = st.columns(5)
with f1:
    st.session_state.r_cultures = st.multiselect(
        "Cultures", OPT["cultures"],
        default=st.session_state.r_cultures, key="_r_cultures"
    )
with f2:
    st.session_state.r_regions = st.multiselect(
        "Régions", OPT["regions"],
        default=st.session_state.r_regions, key="_r_regions"
    )
with f3:
    st.session_state.r_zones = st.multiselect(
        "Zones climatiques", OPT["zones"],
        default=st.session_state.r_zones, key="_r_zones"
    )
with f4:
    st.session_state.r_trimestres = st.multiselect(
        "Trimestres", OPT["trimestres"],
        default=st.session_state.r_trimestres, key="_r_trimestres"
    )
with f5:
    st.session_state.r_annees = st.multiselect(
        "Années", OPT["annees"],
        default=st.session_state.r_annees, key="_r_annees"
    )

# Section 2 : Climatiques
st.markdown('<div class="filter-label">Indicateurs climatiques</div>', unsafe_allow_html=True)
g1, g2, g3, g4 = st.columns(4)
with g1:
    st.session_state.r_temp = st.slider(
        "Température moy. (°C)",
        float(OPT["T_MIN"]), float(OPT["T_MAX"]),
        (float(st.session_state.r_temp[0]), float(st.session_state.r_temp[1])),
        step=0.5, key="_r_temp"
    )
with g2:
    st.session_state.r_precip = st.slider(
        "Précipitations (mm)",
        int(OPT["P_MIN"]), int(OPT["P_MAX"]),
        (int(st.session_state.r_precip[0]), int(st.session_state.r_precip[1])),
        step=5, key="_r_precip"
    )
with g3:
    st.session_state.r_stress_h = st.slider(
        "Stress hydrique",
        float(OPT["SH_MIN"]), float(OPT["SH_MAX"]),
        (float(st.session_state.r_stress_h[0]), float(st.session_state.r_stress_h[1])),
        step=0.05, key="_r_stress_h"
    )
with g4:
    st.session_state.r_stress_t = st.slider(
        "Stress thermique",
        float(OPT["ST_MIN"]), float(OPT["ST_MAX"]),
        (float(st.session_state.r_stress_t[0]), float(st.session_state.r_stress_t[1])),
        step=0.05, key="_r_stress_t"
    )

# Section 3 : Agricoles
st.markdown('<div class="filter-label">Indicateurs agricoles</div>', unsafe_allow_html=True)
h1, h2, h3, h4 = st.columns(4)
with h1:
    st.session_state.r_vuln = st.slider(
        "Vulnérabilité climatique",
        float(OPT["V_MIN"]), float(OPT["V_MAX"]),
        (float(st.session_state.r_vuln[0]), float(st.session_state.r_vuln[1])),
        step=0.05, key="_r_vuln"
    )
with h2:
    st.session_state.r_prix = st.slider(
        "Prix producteur (Ar/kg)",
        int(OPT["X_MIN"]), int(OPT["X_MAX"]),
        (int(st.session_state.r_prix[0]), int(st.session_state.r_prix[1])),
        step=100, key="_r_prix"
    )
with h3:
    st.session_state.r_rendement = st.slider(
        "Rendement (kg/ha)",
        int(OPT["R_MIN"]), int(OPT["R_MAX"]),
        (int(st.session_state.r_rendement[0]), int(st.session_state.r_rendement[1])),
        step=50, key="_r_rendement"
    )
with h4:
    st.session_state.r_taille = st.selectbox(
        "Nb résultats", [10, 20, 50, 100, 500],
        index=[10,20,50,100,500].index(st.session_state.r_taille)
              if st.session_state.r_taille in [10,20,50,100,500] else 2,
        key="_r_taille"
    )

# Boutons
bb1, bb2, *_ = st.columns([1.2, 1, 6])
apply_clicked = bb1.button("Lancer la recherche", use_container_width=True)
reset_clicked = bb2.button("Réinitialiser",       use_container_width=True)
st.markdown('</div>', unsafe_allow_html=True)

# ── Reset ─────────────────────────────────────────────────────────────────────
if reset_clicked:
    for k, v in DEFAULTS.items():
        st.session_state[k] = v
    st.session_state.pop("r_active", None)
    st.session_state.pop("r_page",   None)
    st.rerun()

if apply_clicked:
    st.session_state["r_active"] = {k: st.session_state[k] for k in DEFAULTS}
    st.session_state["r_page"]   = 1

if "r_active" not in st.session_state:
    st.info("Définissez vos critères puis cliquez sur **Lancer la recherche**.")
    st.stop()

af = st.session_state["r_active"]

# ── Construction requête bool ─────────────────────────────────────────────────
def build_query(af):
    must, filter_, should = [], [], []

    if af["r_cultures"]:    must.append({"terms": {"culture": af["r_cultures"]}})
    if af["r_regions"]:
        for r in af["r_regions"]:
            should.append({"term": {"region": {"value": r, "boost": 2.0}}})
    if af["r_zones"]:       filter_.append({"terms": {"type_zone_climatique": af["r_zones"]}})
    if af["r_trimestres"]:  filter_.append({"terms": {"trimestre": af["r_trimestres"]}})
    if af["r_annees"]:      filter_.append({"terms": {"annee": af["r_annees"]}})

    # Filtres numériques — seulement si slider bougé
    def add_range(field, val, default):
        if val != default:
            filter_.append({"range": {field: {"gte": val[0], "lte": val[1]}}})

    add_range("temperature_moy_c",              af["r_temp"],     (OPT["T_MIN"],  OPT["T_MAX"]))
    add_range("precipitation_mm",               af["r_precip"],   (OPT["P_MIN"],  OPT["P_MAX"]))
    add_range("stress_hydrique",                af["r_stress_h"], (OPT["SH_MIN"], OPT["SH_MAX"]))
    add_range("stress_thermique",               af["r_stress_t"], (OPT["ST_MIN"], OPT["ST_MAX"]))
    add_range("indice_vulnerabilite_climatique",af["r_vuln"],     (OPT["V_MIN"],  OPT["V_MAX"]))
    add_range("prix_producteur_ariary_kg",      af["r_prix"],     (OPT["X_MIN"],  OPT["X_MAX"]))
    add_range("rendement_kg_ha",                af["r_rendement"],(OPT["R_MIN"],  OPT["R_MAX"]))

    # Boosts pertinence
    should += [
        {"range": {"rendement_kg_ha":                {"gte": 1000, "boost": 1.3}}},
        {"range": {"taux_germination_pct":           {"gte": 80,   "boost": 1.1}}},
        {"range": {"indice_vulnerabilite_climatique":{"gte": 0.6,  "boost": 1.2}}},
    ]

    return {
        "size": af["r_taille"],
        "query": {
            "bool": {
                "must":                must,
                "filter":              filter_,
                "should":              should,
                "minimum_should_match": 1 if af["r_regions"] else 0,
            }
        },
        "sort": [{"_score": {"order": "desc"}}, {"date": {"order": "desc"}}],
        "_source": [
            "doc_id","date","annee","trimestre","region","culture",
            "type_zone_climatique","temperature_moy_c","precipitation_mm",
            "indice_secheresse","indice_vulnerabilite_climatique",
            "stress_hydrique","stress_thermique",
            "prix_producteur_ariary_kg","prix_marche_ariary_kg",
            "rendement_kg_ha","production_tonnes","taux_germination_pct",
        ],
    }

query = build_query(af)

# ── Requête ES ────────────────────────────────────────────────────────────────
with st.spinner("Recherche en cours…"):
    try:
        resp = es.search(index=ES_INDEX, body=query)
    except Exception as e:
        st.error(f"Erreur Elasticsearch : {e}")
        st.stop()

hits  = resp["hits"]["hits"]
total = resp["hits"]["total"]["value"]

st.markdown(f"### {total:,} résultat(s) — {len(hits)} chargés")
if total == 0:
    st.warning("Aucun document. Élargissez les critères ou réinitialisez.")
    st.stop()

# ── DataFrame ─────────────────────────────────────────────────────────────────
BG = dict(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", font_color="#c9d1d9")

rows = []
for h in hits:
    s = h["_source"]
    rows.append({
        "Score":          round(h["_score"], 3),
        "Date":           s.get("date",""),
        "Année":          s.get("annee",""),
        "Trimestre":      s.get("trimestre",""),
        "Région":         s.get("region",""),
        "Culture":        s.get("culture",""),
        "Zone clim.":     s.get("type_zone_climatique",""),
        "Temp. (°C)":     s.get("temperature_moy_c",""),
        "Précip. (mm)":   s.get("precipitation_mm",""),
        "Sécheresse":     s.get("indice_secheresse",""),
        "Stress H.":      s.get("stress_hydrique",""),
        "Stress T.":      s.get("stress_thermique",""),
        "Vulnér.":        s.get("indice_vulnerabilite_climatique",""),
        "Prix Ar/kg":     s.get("prix_producteur_ariary_kg",""),
        "Rendement kg/ha":s.get("rendement_kg_ha",""),
        "Production (t)": s.get("production_tonnes",""),
        "Germination (%)":s.get("taux_germination_pct",""),
    })
df = pd.DataFrame(rows)

# ── Onglets ───────────────────────────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["Tableau des résultats", "Visualisations", "Détail document"])

# ─── TAB 1 : Tableau + pagination ────────────────────────────────────────────
with tab1:
    ch1, ch2, ch3, ch4 = st.columns([3, 1, 1, 1])
    with ch1:
        fig_h = px.histogram(
            df, x="Score", nbins=20, title="Distribution scores de pertinence",
            color_discrete_sequence=["#58a6ff"],
            labels={"Score":"Score ES","count":"Nb docs"}
        )
        fig_h.update_layout(height=180, showlegend=False,
                            margin=dict(t=30,b=10,l=10,r=10), **BG)
        st.plotly_chart(fig_h, use_container_width=True)
    ch2.metric("Score max",   f"{df['Score'].max():.3f}")
    ch3.metric("Score moy.",  f"{df['Score'].mean():.3f}")
    ch4.metric("Score min",   f"{df['Score'].min():.3f}")

    # Pagination
    PAGE_SIZE = 15
    nb_pages  = max(1, (len(df) - 1) // PAGE_SIZE + 1)
    if "r_page" not in st.session_state:
        st.session_state["r_page"] = 1
    st.session_state["r_page"] = min(st.session_state["r_page"], nb_pages)

    pc1, pc2, pc3, pc4 = st.columns([4, 1, 1, 1])
    debut = (st.session_state["r_page"] - 1) * PAGE_SIZE + 1
    fin   = min(st.session_state["r_page"] * PAGE_SIZE, len(df))
    pc1.caption(f"Résultats {debut}–{fin} sur {len(df)} · Page {st.session_state['r_page']}/{nb_pages}")
    with pc2:
        if st.button("Préc.", disabled=st.session_state["r_page"] <= 1, key="btn_prev"):
            st.session_state["r_page"] -= 1
            st.rerun()
    pc3.markdown(f"<p style='text-align:center;padding-top:6px'><b>{st.session_state['r_page']}/{nb_pages}</b></p>",
                 unsafe_allow_html=True)
    with pc4:
        if st.button("Suiv.", disabled=st.session_state["r_page"] >= nb_pages, key="btn_next"):
            st.session_state["r_page"] += 1
            st.rerun()

    df_page = df.iloc[(st.session_state["r_page"]-1)*PAGE_SIZE : st.session_state["r_page"]*PAGE_SIZE]
    styled = df_page.style
    score_cols  = [c for c in ["Score"]                           if c in df_page.columns]
    stress_cols = [c for c in ["Stress H.","Stress T.","Vulnér."] if c in df_page.columns]
    if score_cols:  styled = styled.background_gradient(subset=score_cols,  cmap="YlGn")
    if stress_cols: styled = styled.background_gradient(subset=stress_cols, cmap="OrRd")
    styled = styled.format({"Score": "{:.3f}"})
    st.dataframe(styled, use_container_width=True, height=450)

    ce1, ce2 = st.columns([1, 5])
    csv = df.to_csv(index=False).encode("utf-8")
    ce1.download_button("Exporter CSV", csv, "resultats_recherche.csv", "text/csv")
    ce2.caption(f"{len(df)} enregistrements")

# ─── TAB 2 : Visualisations ──────────────────────────────────────────────────
with tab2:
    va, vb = st.columns(2)
    with va:
        cult_cnt = df["Culture"].value_counts().reset_index()
        cult_cnt.columns = ["Culture","Nb"]
        fig = px.bar(cult_cnt, x="Nb", y="Culture", orientation="h",
                     title="Résultats par culture",
                     color="Nb", color_continuous_scale="Blues")
        fig.update_layout(**BG)
        st.plotly_chart(fig, use_container_width=True)

    with vb:
        reg_cnt = df["Région"].value_counts().head(15).reset_index()
        reg_cnt.columns = ["Région","Nb"]
        fig = px.bar(reg_cnt, x="Nb", y="Région", orientation="h",
                     title="Top 15 régions",
                     color="Nb", color_continuous_scale="Teal")
        fig.update_layout(**BG)
        st.plotly_chart(fig, use_container_width=True)

    vc, vd = st.columns(2)
    with vc:
        num_rdt = pd.to_numeric(df["Rendement kg/ha"], errors="coerce")
        if num_rdt.notna().any():
            df2 = df.copy(); df2["Rendement kg/ha"] = num_rdt
            fig = px.box(df2.dropna(subset=["Rendement kg/ha","Culture"]),
                         x="Culture", y="Rendement kg/ha",
                         title="Rendements par culture", color="Culture")
            fig.update_layout(**BG, showlegend=False)
            fig.update_xaxes(tickangle=-30)
            st.plotly_chart(fig, use_container_width=True)

    with vd:
        sh = pd.to_numeric(df["Stress H."], errors="coerce")
        rdt = pd.to_numeric(df["Rendement kg/ha"], errors="coerce")
        vuln = pd.to_numeric(df["Vulnér."], errors="coerce")
        if sh.notna().any() and rdt.notna().any():
            df3 = df.copy()
            df3["Stress H."] = sh; df3["Rendement kg/ha"] = rdt; df3["Vulnér."] = vuln
            fig = px.scatter(df3.dropna(subset=["Stress H.","Rendement kg/ha"]),
                             x="Stress H.", y="Rendement kg/ha",
                             color="Vulnér.", size="Score",
                             title="Stress hydrique vs Rendement",
                             color_continuous_scale="RdYlGn_r",
                             trendline="ols")
            fig.update_layout(**BG)
            st.plotly_chart(fig, use_container_width=True)

# ─── TAB 3 : Détail document ─────────────────────────────────────────────────
with tab3:
    if not hits:
        st.info("Aucun document.")
    else:
        choix = st.selectbox(
            "Sélectionner un document",
            range(len(hits)),
            format_func=lambda i: (
                f"[Score {hits[i]['_score']:.2f}]  "
                f"{hits[i]['_source'].get('region','')} | "
                f"{hits[i]['_source'].get('culture','')} "
                f"({hits[i]['_source'].get('date','')})"
            ),
            key="detail_choix"
        )
        src = hits[choix]["_source"]
        d1, d2, d3, d4 = st.columns(4)
        d1.metric("Score",    round(hits[choix]["_score"], 3))
        d2.metric("Culture",  src.get("culture","—"))
        d3.metric("Région",   src.get("region","—"))
        d4.metric("Zone",     src.get("type_zone_climatique","—"))

        d5, d6, d7, d8 = st.columns(4)
        d5.metric("Temp.",      f"{src.get('temperature_moy_c','—')} °C")
        d6.metric("Stress H.",  src.get("stress_hydrique","—"))
        d7.metric("Rendement",  f"{src.get('rendement_kg_ha','—')} kg/ha")
        d8.metric("Sécheresse", src.get("indice_secheresse","—"))

        st.markdown("**Document JSON complet**")
        st.json(src)

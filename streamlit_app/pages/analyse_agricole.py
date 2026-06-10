"""
pages/analyse_agricole.py — version simplifiée
Filtres conservés : Cultures · Régions · Stade phénologique · Période · Rendement
Supprimés : Zone climatique · Zone agro-éco · Trimestre · Prix · Stress · Qualité · Coût · Superficie
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import sys, os

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT_DIR not in sys.path:
    sys.path.append(ROOT_DIR)

from es_client.search import ES_INDEX, get_es_client

st.set_page_config(page_title="Analyse agricole", page_icon="🌾", layout="wide")

# ── CSS MODE SOMBRE ───────────────────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Syne:wght@600;700;800&family=DM+Sans:wght@300;400;500&display=swap');
    .stApp, .main, [data-testid="stAppViewContainer"] {
        background-color: #0b0f0c !important; color: #dde8dd !important;
    }
    [data-testid="stHeader"] { background-color: #0b0f0c !important; }
    section[data-testid="stSidebar"] {
        background: #121a13 !important; border-right: 1px solid #1e3320;
    }
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] .stMarkdown,
    section[data-testid="stSidebar"] p { color: #a8c4a8 !important; }
    .main-header {
        background: linear-gradient(135deg, #0a1a0d 0%, #12301a 55%, #1a4825 100%);
        padding: 1.2rem 2rem; border-radius: 12px; margin-bottom: 1.5rem;
        border: 1px solid #2a5c35;
    }
    .main-header h1 { color: #a3e4a3; margin: 0; font-size: 1.8rem; font-weight: 700; }
    .main-header p  { color: rgba(163,228,163,0.65); margin: 0; font-size: 0.9rem; }
    .filter-panel {
        background: #121a13; border: 1.5px solid #2a5c35;
        border-radius: 10px; padding: 1rem 1.2rem; margin-bottom: 1.2rem;
    }
    .filter-section-title {
        font-weight: 700; color: #6fcf6f;
        font-size: 0.82rem; text-transform: uppercase;
        letter-spacing: 0.6px; margin: 0.8rem 0 0.3rem 0;
    }
    div[data-testid="metric-container"] {
        background: #121a13 !important; border: 1px solid #2a5c35 !important;
        border-radius: 10px; padding: 0.6rem 1rem;
        box-shadow: 0 2px 12px rgba(0,0,0,0.5);
    }
    div[data-testid="metric-container"] label { color: #6fcf6f !important; font-weight: 600; }
    div[data-testid="metric-container"] [data-testid="stMetricValue"] { color: #d4f5d4 !important; }
    div[data-testid="stButton"] > button {
        border-radius: 8px !important; font-weight: 600 !important;
        font-size: 0.9rem !important; transition: all 0.2s ease !important;
    }
    div[data-testid="stButton"]:nth-of-type(1) > button {
        background: linear-gradient(135deg, #12301a, #2a5c35) !important;
        color: #a3e4a3 !important; border: none !important;
    }
    div[data-testid="stButton"]:nth-of-type(2) > button {
        background: #1c2a1e !important; color: #7a917a !important;
        border: 1px solid #2a3c2a !important;
    }
    [data-testid="stSelectbox"] > div > div,
    [data-testid="stMultiSelect"] > div > div {
        background: #1c2a1e !important; border: 1px solid #2a3c2a !important;
        color: #a8c4a8 !important;
    }
    [data-testid="stSlider"] div[role="slider"] { background: #3a8c45 !important; }
    [data-testid="stDataFrame"] {
        background: #121a13 !important; border: 1px solid #2a3c2a !important; border-radius: 8px;
    }
    [data-testid="stDataFrame"] th { background: #1c2a1e !important; color: #6fcf6f !important; }
    [data-testid="stDataFrame"] td { color: #a8c4a8 !important; }
    button[data-baseweb="tab"] {
        background: #121a13 !important; color: #7a917a !important;
        border-bottom: 2px solid #2a3c2a !important;
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        color: #6fcf6f !important; border-bottom: 2px solid #3a8c45 !important;
        background: #0b0f0c !important;
    }
    [data-testid="stExpander"] {
        background: #121a13 !important; border: 1px solid #2a3c2a !important; border-radius: 8px;
    }
    [data-testid="stExpander"] summary { color: #a8c4a8 !important; }
    [data-testid="stInfo"]    { background: #0d1f0f !important; border-left: 4px solid #3a8c45; color: #a3e4a3 !important; }
    [data-testid="stWarning"] { background: #2a2010 !important; border-left: 4px solid #d4a017; color: #e0cfa0 !important; }
    [data-testid="stDownloadButton"] > button {
        background: #1c2a1e !important; color: #6fcf6f !important;
        border: 1px solid #2a5c35 !important; border-radius: 8px !important;
    }
    .stMarkdown, p, h1, h2, h3, h4, caption { color: #a8c4a8 !important; }
    hr { border-color: #2a3c2a !important; }
</style>
""", unsafe_allow_html=True)

# ── Titre ─────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="main-header">
    <h1>Analyse agricole — Madagascar</h1>
    <p>Prix, rendements, biomasse, stress et biométrie des cultures par région et par stade</p>
</div>
""", unsafe_allow_html=True)

# ── Connexion ES ──────────────────────────────────────────────────────────────
try:
    es = get_es_client()
except Exception as e:
    st.error(f"Connexion Elasticsearch impossible : {e}")
    st.stop()

# ── Options dynamiques ────────────────────────────────────────────────────────
@st.cache_data(ttl=300)
def get_options():
    try:
        resp = es.search(index=ES_INDEX, body={
            "size": 0,
            "aggs": {
                "cultures": {"terms": {"field": "culture",            "size": 100}},
                "regions":  {"terms": {"field": "region",             "size": 100}},
                "stades":   {"terms": {"field": "stade_phenologique", "size": 20}},
                "rdt_min":  {"min":   {"field": "rendement_kg_ha"}},
                "rdt_max":  {"max":   {"field": "rendement_kg_ha"}},
            }
        })
        a = resp["aggregations"]
        def bk(k): return sorted([b["key"] for b in a[k]["buckets"]])
        def vi(k, d=0): return int(a[k]["value"] or d)
        return {
            "cultures": bk("cultures"),
            "regions":  bk("regions"),
            "stades":   bk("stades"),
            "rdt_min":  vi("rdt_min"),
            "rdt_max":  vi("rdt_max", 10000),
        }
    except Exception:
        return {
            "cultures": [], "regions": [], "stades": [],
            "rdt_min": 0, "rdt_max": 10000,
        }

OPT = get_options()

# ── Session state defaults ────────────────────────────────────────────────────
DEFAULTS = dict(
    ag_cultures  = OPT["cultures"][:4] if len(OPT["cultures"]) >= 4 else OPT["cultures"],
    ag_regions   = [],
    ag_stade     = "Tous",
    ag_annees    = (2018, 2023),
    ag_rendement = (OPT["rdt_min"], OPT["rdt_max"]),
)
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ── Panneau filtres ───────────────────────────────────────────────────────────
st.markdown('<div class="filter-panel">', unsafe_allow_html=True)
st.markdown("Filtres d'analyse agricole")

st.markdown('<div class="filter-section-title">Cultures & Zones</div>', unsafe_allow_html=True)
fc1, fc2, fc3 = st.columns(3)

with fc1:
    st.session_state.ag_cultures = st.multiselect(
        "Cultures", OPT["cultures"],
        default=[c for c in st.session_state.ag_cultures if c in OPT["cultures"]],
        key="_w_ag_cultures"
    )
with fc2:
    st.session_state.ag_regions = st.multiselect(
        "Régions", OPT["regions"],
        default=[r for r in st.session_state.ag_regions if r in OPT["regions"]],
        key="_w_ag_regions"
    )
with fc3:
    stades_opts = ["Tous"] + OPT["stades"]
    cur_stade = st.session_state.ag_stade if st.session_state.ag_stade in stades_opts else "Tous"
    st.session_state.ag_stade = st.selectbox(
        "Stade phénologique", stades_opts,
        index=stades_opts.index(cur_stade), key="_w_ag_stade"
    )

st.markdown('<div class="filter-section-title">Période & Rendement</div>', unsafe_allow_html=True)
fp1, fp2 = st.columns(2)

with fp1:
    st.session_state.ag_annees = st.slider(
        "Période", 2015, 2023,
        (st.session_state.ag_annees[0], st.session_state.ag_annees[1]),
        key="_w_ag_annees"
    )
with fp2:
    st.session_state.ag_rendement = st.slider(
        "Rendement (kg/ha)", OPT["rdt_min"], OPT["rdt_max"],
        (st.session_state.ag_rendement[0], st.session_state.ag_rendement[1]),
        step=50, key="_w_ag_rendement"
    )

bc1, bc2, *_ = st.columns([1.2, 1, 6])
apply_clicked = bc1.button("Lancer l'analyse", use_container_width=True)
reset_clicked = bc2.button("Réinitialiser",    use_container_width=True)
st.markdown('</div>', unsafe_allow_html=True)

# ── Réinitialisation ──────────────────────────────────────────────────────────
if reset_clicked:
    for k, v in DEFAULTS.items():
        st.session_state[k] = v
    if "ag_active" in st.session_state:
        del st.session_state["ag_active"]
    st.rerun()

# ── Appliquer ─────────────────────────────────────────────────────────────────
if apply_clicked:
    if not st.session_state.ag_cultures:
        st.warning("Sélectionnez au moins une culture.")
        st.stop()
    st.session_state["ag_active"] = {k: st.session_state[k] for k in DEFAULTS}

if "ag_active" not in st.session_state:
    st.info("Définissez vos filtres puis cliquez sur **Lancer l'analyse**.")
    st.stop()

af = st.session_state["ag_active"]
if not af["ag_cultures"]:
    st.warning("Sélectionnez au moins une culture.")
    st.stop()

# ── Requête Elasticsearch ─────────────────────────────────────────────────────
@st.cache_data(ttl=300)
def get_donnees_agricoles(
    cultures, regions, stade,
    annee_debut, annee_fin,
    rdt_min, rdt_max,
):
    filtre = [
        {"range": {"annee":          {"gte": annee_debut, "lte": annee_fin}}},
        {"range": {"rendement_kg_ha": {"gte": rdt_min,    "lte": rdt_max}}},
    ]
    if cultures: filtre.append({"terms": {"culture": list(cultures)}})
    if regions:  filtre.append({"terms": {"region":  list(regions)}})
    if stade != "Tous": filtre.append({"term": {"stade_phenologique": stade}})

    query = {
        "size": 0,
        "query": {"bool": {"filter": filtre}},
        "aggs": {
            "par_culture": {
                "terms": {"field": "culture", "size": 100},
                "aggs": {
                    "prix_prod":        {"avg": {"field": "prix_producteur_ariary_kg"}},
                    "prix_marche":      {"avg": {"field": "prix_marche_ariary_kg"}},
                    "rendement":        {"avg": {"field": "rendement_kg_ha"}},
                    "production":       {"sum": {"field": "production_tonnes"}},
                    "superficie":       {"avg": {"field": "superficie_ha"}},
                    "biomasse_fraiche": {"avg": {"field": "biomasse_fraiche_kg_m2"}},
                    "biomasse_seche":   {"avg": {"field": "biomasse_seche_kg_m2"}},
                    "hauteur":          {"avg": {"field": "hauteur_plante_cm"}},
                    "stress_h":         {"avg": {"field": "stress_hydrique"}},
                    "stress_t":         {"avg": {"field": "stress_thermique"}},
                    "germination":      {"avg": {"field": "taux_germination_pct"}},
                    "chlorophylle":     {"avg": {"field": "indice_chlorophylle"}},
                    "teneur_eau":       {"avg": {"field": "teneur_eau_pct"}},
                    "export_t":         {"sum": {"field": "exportation_tonnes"}},
                    "import_t":         {"sum": {"field": "importation_tonnes"}},
                    "valeur_export":    {"sum": {"field": "valeur_export_usd"}},
                    "cout_intrant":     {"avg": {"field": "cout_intrant_ariary_ha"}},
                    "par_annee": {
                        "terms": {"field": "annee", "size": 20, "order": {"_key": "asc"}},
                        "aggs": {
                            "prix_moy": {"avg": {"field": "prix_producteur_ariary_kg"}},
                            "rdt_moy":  {"avg": {"field": "rendement_kg_ha"}},
                        }
                    }
                }
            },
            "par_region": {
                "terms": {"field": "region", "size": 50},
                "aggs": {
                    "stress_h":      {"avg": {"field": "stress_hydrique"}},
                    "stress_t":      {"avg": {"field": "stress_thermique"}},
                    "rendement":     {"avg": {"field": "rendement_kg_ha"}},
                    "prix_moy":      {"avg": {"field": "prix_producteur_ariary_kg"}},
                    "production":    {"sum": {"field": "production_tonnes"}},
                    "irrigation":    {"avg": {"field": "acces_irrigation_pct"}},
                    "vulnerabilite": {"avg": {"field": "indice_vulnerabilite_climatique"}},
                    "cout_intrant":  {"avg": {"field": "cout_intrant_ariary_ha"}},
                }
            },
            "par_stade": {
                "terms": {"field": "stade_phenologique", "size": 20},
                "aggs": {
                    "stress_h":    {"avg": {"field": "stress_hydrique"}},
                    "stress_t":    {"avg": {"field": "stress_thermique"}},
                    "germination": {"avg": {"field": "taux_germination_pct"}},
                    "biomasse":    {"avg": {"field": "biomasse_fraiche_kg_m2"}},
                    "rendement":   {"avg": {"field": "rendement_kg_ha"}},
                }
            },
            "par_qualite": {
                "terms": {"field": "qualite_grain", "size": 10},
                "aggs": {
                    "rendement":   {"avg": {"field": "rendement_kg_ha"}},
                    "stress_h":    {"avg": {"field": "stress_hydrique"}},
                    "stress_t":    {"avg": {"field": "stress_thermique"}},
                    "germination": {"avg": {"field": "taux_germination_pct"}},
                    "nb":          {"value_count": {"field": "doc_id"}},
                }
            },
            "par_zone": {
                "terms": {"field": "type_zone_climatique", "size": 20},
                "aggs": {
                    "rendement":  {"avg": {"field": "rendement_kg_ha"}},
                    "stress_h":   {"avg": {"field": "stress_hydrique"}},
                    "prix_moy":   {"avg": {"field": "prix_producteur_ariary_kg"}},
                    "production": {"sum": {"field": "production_tonnes"}},
                }
            },
        }
    }

    resp = es.search(index=ES_INDEX, body=query)
    agg  = resp["aggregations"]

    def safe(val, dec=2): return round(val or 0, dec)

    df_cult = pd.DataFrame([{
        "culture":          b["key"],
        "prix_prod":        safe(b["prix_prod"]["value"], 0),
        "prix_marche":      safe(b["prix_marche"]["value"], 0),
        "ecart_prix":       safe((b["prix_marche"]["value"] or 0) - (b["prix_prod"]["value"] or 0), 0),
        "rendement":        safe(b["rendement"]["value"], 1),
        "production_t":     safe(b["production"]["value"], 0),
        "superficie_ha":    safe(b["superficie"]["value"], 1),
        "biomasse_fraiche": safe(b["biomasse_fraiche"]["value"]),
        "biomasse_seche":   safe(b["biomasse_seche"]["value"]),
        "hauteur_cm":       safe(b["hauteur"]["value"], 1),
        "stress_hydrique":  safe(b["stress_h"]["value"], 3),
        "stress_thermique": safe(b["stress_t"]["value"], 3),
        "germination_pct":  safe(b["germination"]["value"], 1),
        "chlorophylle":     safe(b["chlorophylle"]["value"], 1),
        "teneur_eau_pct":   safe(b["teneur_eau"]["value"], 1),
        "export_t":         safe(b["export_t"]["value"], 0),
        "import_t":         safe(b["import_t"]["value"], 0),
        "valeur_export_usd":safe(b["valeur_export"]["value"], 0),
        "cout_intrant":     safe(b["cout_intrant"]["value"], 0),
        "_annees":          b["par_annee"]["buckets"],
    } for b in agg["par_culture"]["buckets"]])

    df_reg = pd.DataFrame([{
        "region":           b["key"],
        "stress_hydrique":  safe(b["stress_h"]["value"], 3),
        "stress_thermique": safe(b["stress_t"]["value"], 3),
        "rendement":        safe(b["rendement"]["value"], 1),
        "prix_moy":         safe(b["prix_moy"]["value"], 0),
        "production_t":     safe(b["production"]["value"], 0),
        "irrigation_pct":   safe(b["irrigation"]["value"], 1),
        "vulnerabilite":    safe(b["vulnerabilite"]["value"], 3),
        "cout_intrant":     safe(b["cout_intrant"]["value"], 0),
    } for b in agg["par_region"]["buckets"]])

    df_stade = pd.DataFrame([{
        "stade":           b["key"],
        "stress_hydrique": safe(b["stress_h"]["value"], 3),
        "stress_thermique":safe(b["stress_t"]["value"], 3),
        "germination_pct": safe(b["germination"]["value"], 1),
        "biomasse":        safe(b["biomasse"]["value"]),
        "rendement":       safe(b["rendement"]["value"], 1),
    } for b in agg["par_stade"]["buckets"]])

    ORDRE_QUALITE = ["Très Mauvaise", "Mauvaise", "Moyenne", "Bonne", "Très Bonne"]
    df_qualite = pd.DataFrame([{
        "qualite_grain":   b["key"],
        "rendement":       safe(b["rendement"]["value"], 1),
        "stress_hydrique": safe(b["stress_h"]["value"], 3),
        "stress_thermique":safe(b["stress_t"]["value"], 3),
        "germination_pct": safe(b["germination"]["value"], 1),
        "nb":              b["doc_count"],
    } for b in agg["par_qualite"]["buckets"]])
    if not df_qualite.empty:
        df_qualite["qualite_grain"] = pd.Categorical(
            df_qualite["qualite_grain"], categories=ORDRE_QUALITE, ordered=True
        )
        df_qualite = df_qualite.sort_values("qualite_grain")

    df_zone = pd.DataFrame([{
        "zone":        b["key"],
        "rendement":   safe(b["rendement"]["value"], 1),
        "stress_h":    safe(b["stress_h"]["value"], 3),
        "prix_moy":    safe(b["prix_moy"]["value"], 0),
        "production_t":safe(b["production"]["value"], 0),
    } for b in agg["par_zone"]["buckets"]])

    return df_cult, df_reg, df_stade, df_qualite, df_zone


df_cult, df_reg, df_stade, df_qualite, df_zone = get_donnees_agricoles(
    tuple(af["ag_cultures"]), tuple(af["ag_regions"]),
    af["ag_stade"],
    af["ag_annees"][0],    af["ag_annees"][1],
    af["ag_rendement"][0], af["ag_rendement"][1],
)

if df_cult.empty:
    st.warning("Aucune donnée pour ces filtres. Essayez d'élargir la sélection.")
    st.stop()

# ── KPIs ──────────────────────────────────────────────────────────────────────
c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Prix prod. moy.",  f"{df_cult['prix_prod'].mean():,.0f} Ar/kg")
c2.metric("Rendement moy.",   f"{df_cult['rendement'].mean():,.0f} kg/ha")
c3.metric("Biomasse moy.",    f"{df_cult['biomasse_fraiche'].mean():.2f} kg/m²")
c4.metric("Stress hydrique",  f"{df_cult['stress_hydrique'].mean():.2f}")
c5.metric("Stress thermique", f"{df_cult['stress_thermique'].mean():.2f}")
c6.metric("Germination moy.", f"{df_cult['germination_pct'].mean():.1f}%")
st.markdown("---")

with st.expander("Filtres appliqués"):
    rc = st.columns(4)
    rc[0].markdown(f"**Cultures :** {', '.join(af['ag_cultures'])}")
    rc[1].markdown(f"**Régions :** {', '.join(af['ag_regions']) or 'Toutes'}")
    rc[2].markdown(f"**Stade :** {af['ag_stade']}")
    rc[3].markdown(f"**Période :** {af['ag_annees'][0]}–{af['ag_annees'][1]}")
    rc[0].markdown(f"**Rendement :** {af['ag_rendement'][0]:,}–{af['ag_rendement'][1]:,} kg/ha")

# ── Dark template ─────────────────────────────────────────────────────────────
DARK = dict(
    plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
    font_color="#a8c4a8",
    xaxis=dict(gridcolor="#2a3c2a", zerolinecolor="#2a3c2a"),
    yaxis=dict(gridcolor="#2a3c2a", zerolinecolor="#2a3c2a"),
)
def dark_fig(fig):
    fig.update_layout(**DARK)
    return fig

# ── Onglets ───────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "Prix & Production", "Rendement & Biomasse", "Stress",
    "Biométrie", "Export / Import", "Par région", "Tableau complet",
])

# ── TAB 1 ─────────────────────────────────────────────────────────────────────
with tab1:
    col_a, col_b = st.columns(2)
    with col_a:
        fig = px.bar(
            df_cult.sort_values("prix_prod"),
            x="prix_prod", y="culture", orientation="h",
            color="ecart_prix", color_continuous_scale="RdYlGn",
            title="Prix producteur moyen (Ar/kg) — couleur = écart marché",
            labels={"prix_prod":"Prix prod. (Ar/kg)","culture":"Culture","ecart_prix":"Écart (Ar/kg)"},
            text="prix_prod",
        )
        fig.update_traces(texttemplate="%{text:,.0f}", textposition="outside")
        st.plotly_chart(dark_fig(fig), use_container_width=True)
    with col_b:
        df_s = df_cult.sort_values("prix_prod")
        fig2 = go.Figure([
            go.Bar(name="Prix producteur", x=df_s["culture"], y=df_s["prix_prod"],  marker_color="#3a8c45"),
            go.Bar(name="Prix marché",     x=df_s["culture"], y=df_s["prix_marche"],marker_color="#d4a017"),
        ])
        fig2.update_layout(barmode="group", title="Prix producteur vs marché",
                           xaxis_title="Culture", yaxis_title="Ariary/kg", **DARK)
        st.plotly_chart(fig2, use_container_width=True)

    rows_evo = []
    for _, row in df_cult.iterrows():
        for b in row["_annees"]:
            rows_evo.append({
                "culture": row["culture"], "annee": b["key"],
                "prix": round(b["prix_moy"]["value"] or 0, 0),
                "rendement": round(b["rdt_moy"]["value"] or 0, 1),
            })
    if rows_evo:
        df_evo = pd.DataFrame(rows_evo)
        col_c, col_d = st.columns(2)
        with col_c:
            fig3 = px.line(df_evo.sort_values("annee"), x="annee", y="prix", color="culture",
                markers=True, title="Évolution annuelle du prix producteur",
                labels={"prix":"Prix (Ar/kg)","annee":"Année"})
            st.plotly_chart(dark_fig(fig3), use_container_width=True)
        with col_d:
            fig4 = px.line(df_evo.sort_values("annee"), x="annee", y="rendement", color="culture",
                markers=True, title="Évolution annuelle du rendement",
                labels={"rendement":"Rendement (kg/ha)","annee":"Année"})
            st.plotly_chart(dark_fig(fig4), use_container_width=True)

    col_e, col_f = st.columns(2)
    with col_e:
        fig5 = px.pie(df_cult, values="production_t", names="culture",
            title="Part de production totale (tonnes)", hole=0.4)
        fig5.update_layout(paper_bgcolor="rgba(0,0,0,0)", font_color="#a8c4a8")
        st.plotly_chart(fig5, use_container_width=True)
    with col_f:
        fig6 = px.bar(df_cult.sort_values("cout_intrant"),
            x="cout_intrant", y="culture", orientation="h",
            color="cout_intrant", color_continuous_scale="YlOrRd",
            title="Coût moyen des intrants (Ar/ha)",
            labels={"cout_intrant":"Coût (Ar/ha)","culture":"Culture"}, text="cout_intrant")
        fig6.update_traces(texttemplate="%{text:,.0f}", textposition="outside")
        st.plotly_chart(dark_fig(fig6), use_container_width=True)

# ── TAB 2 ─────────────────────────────────────────────────────────────────────
with tab2:
    col_a, col_b = st.columns(2)
    with col_a:
        fig = px.bar(df_cult.sort_values("rendement"),
            x="rendement", y="culture", orientation="h",
            color="rendement", color_continuous_scale="Greens",
            title="Rendement moyen (kg/ha)",
            labels={"rendement":"Rendement (kg/ha)","culture":"Culture"}, text="rendement")
        fig.update_traces(texttemplate="%{text:,.0f}", textposition="outside")
        st.plotly_chart(dark_fig(fig), use_container_width=True)
    with col_b:
        fig = px.scatter(df_cult, x="biomasse_fraiche", y="rendement",
            size="superficie_ha", color="culture",
            hover_name="culture", hover_data=["germination_pct","cout_intrant"],
            title="Biomasse fraîche vs Rendement (taille = superficie)",
            labels={"biomasse_fraiche":"Biomasse fraîche (kg/m²)","rendement":"Rendement (kg/ha)"})
        st.plotly_chart(dark_fig(fig), use_container_width=True)

    df_s = df_cult.sort_values("biomasse_fraiche")
    fig = go.Figure([
        go.Bar(name="Fraîche (kg/m²)", x=df_s["culture"], y=df_s["biomasse_fraiche"], marker_color="#3a8c45"),
        go.Bar(name="Sèche (kg/m²)",   x=df_s["culture"], y=df_s["biomasse_seche"],   marker_color="#6fcf6f"),
    ])
    fig.update_layout(barmode="group", title="Biomasse fraîche vs sèche",
                      xaxis_title="Culture", yaxis_title="kg/m²", **DARK)
    st.plotly_chart(fig, use_container_width=True)

# ── TAB 3 ─────────────────────────────────────────────────────────────────────
with tab3:
    col_a, col_b = st.columns(2)
    with col_a:
        fig = px.scatter(df_cult, x="stress_hydrique", y="stress_thermique",
            size="rendement", color="culture", hover_name="culture",
            hover_data=["germination_pct"],
            title="Carte de stress : hydrique vs thermique",
            labels={"stress_hydrique":"Stress H. (0-1)","stress_thermique":"Stress T. (0-1)"})
        fig.add_hline(y=0.7, line_dash="dash", line_color="#ff6b6b", annotation_text="Seuil T. critique")
        fig.add_vline(x=0.7, line_dash="dash", line_color="#ffa857", annotation_text="Seuil H. critique")
        fig.add_annotation(x=0.85, y=0.85, text="Zone critique", showarrow=False,
                           font=dict(color="#ff6b6b", size=11))
        st.plotly_chart(dark_fig(fig), use_container_width=True)
    with col_b:
        fig = px.bar(df_reg.sort_values("stress_hydrique"),
            x="stress_hydrique", y="region", orientation="h",
            color="stress_hydrique", color_continuous_scale="RdYlGn_r",
            title="Stress hydrique moyen par région",
            labels={"stress_hydrique":"Stress hydrique","region":"Région"})
        fig.add_vline(x=0.7, line_dash="dash", line_color="#ff6b6b")
        st.plotly_chart(dark_fig(fig), use_container_width=True)

    if not df_stade.empty:
        fig = go.Figure([
            go.Bar(name="Stress hydrique",  x=df_stade["stade"], y=df_stade["stress_hydrique"],  marker_color="#2979c5"),
            go.Bar(name="Stress thermique", x=df_stade["stade"], y=df_stade["stress_thermique"], marker_color="#e53935"),
        ])
        fig.update_layout(barmode="group", title="Stress par stade phénologique",
                          xaxis_title="Stade", yaxis_title="Stress (0–1)", **DARK)
        st.plotly_chart(fig, use_container_width=True)

    if not df_qualite.empty:
        fig = px.bar(df_qualite, x="qualite_grain", y="rendement",
            color="stress_hydrique", color_continuous_scale="RdYlGn_r",
            title="Rendement par qualité de grain (couleur = stress hydrique)",
            labels={"qualite_grain":"Qualité grain","rendement":"Rendement (kg/ha)"}, text="rendement")
        fig.update_traces(texttemplate="%{text:,.0f}", textposition="outside")
        st.plotly_chart(dark_fig(fig), use_container_width=True)

# ── TAB 4 ─────────────────────────────────────────────────────────────────────
with tab4:
    col_a, col_b = st.columns(2)
    with col_a:
        fig = px.bar(df_cult.sort_values("hauteur_cm"),
            x="hauteur_cm", y="culture", orientation="h",
            color="hauteur_cm", color_continuous_scale="Greens",
            title="Hauteur moyenne des plants (cm)",
            labels={"hauteur_cm":"Hauteur (cm)","culture":"Culture"}, text="hauteur_cm")
        fig.update_traces(texttemplate="%{text:.1f}", textposition="outside")
        st.plotly_chart(dark_fig(fig), use_container_width=True)
    with col_b:
        fig = px.bar(df_cult.sort_values("germination_pct"),
            x="germination_pct", y="culture", orientation="h",
            color="germination_pct", color_continuous_scale="YlGn",
            title="Taux de germination moyen (%)",
            labels={"germination_pct":"Germination (%)","culture":"Culture"}, text="germination_pct")
        fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
        st.plotly_chart(dark_fig(fig), use_container_width=True)

    col_c, col_d = st.columns(2)
    with col_c:
        fig = px.bar(df_cult.sort_values("chlorophylle"),
            x="chlorophylle", y="culture", orientation="h",
            color="chlorophylle", color_continuous_scale="Greens",
            title="Indice de chlorophylle moyen",
            labels={"chlorophylle":"Indice chlorophylle","culture":"Culture"})
        st.plotly_chart(dark_fig(fig), use_container_width=True)
    with col_d:
        fig = px.bar(df_cult.sort_values("teneur_eau_pct"),
            x="teneur_eau_pct", y="culture", orientation="h",
            color="teneur_eau_pct", color_continuous_scale="Blues",
            title="Teneur en eau moyenne (%)",
            labels={"teneur_eau_pct":"Teneur eau (%)","culture":"Culture"})
        st.plotly_chart(dark_fig(fig), use_container_width=True)

    st.markdown("**Profil biométrique comparatif par culture**")
    cats   = ["germination_pct","chlorophylle","teneur_eau_pct","hauteur_cm","biomasse_fraiche"]
    labels = ["Germination","Chlorophylle","Teneur eau","Hauteur","Biomasse"]
    fig_r  = go.Figure()
    for _, row in df_cult.iterrows():
        maxvals = [100, df_cult["chlorophylle"].max() or 1,
                   100, df_cult["hauteur_cm"].max() or 1,
                   df_cult["biomasse_fraiche"].max() or 1]
        vals = [row[c] / m for c, m in zip(cats, maxvals)]
        vals.append(vals[0])
        fig_r.add_trace(go.Scatterpolar(
            r=vals, theta=labels + [labels[0]],
            fill="toself", name=row["culture"], opacity=0.6))
    fig_r.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0,1], gridcolor="#2a3c2a"),
                   bgcolor="rgba(0,0,0,0)"),
        title="Radar biométrique (normalisé)",
        paper_bgcolor="rgba(0,0,0,0)", font_color="#a8c4a8")
    st.plotly_chart(fig_r, use_container_width=True)

# ── TAB 5 ─────────────────────────────────────────────────────────────────────
with tab5:
    col_a, col_b = st.columns(2)
    with col_a:
        df_s = df_cult.sort_values("export_t")
        fig = go.Figure([
            go.Bar(name="Export (t)", x=df_s["culture"], y=df_s["export_t"], marker_color="#1e88e5"),
            go.Bar(name="Import (t)", x=df_s["culture"], y=df_s["import_t"], marker_color="#e53935"),
        ])
        fig.update_layout(barmode="group", title="Export vs Import (tonnes)",
                          xaxis_title="Culture", yaxis_title="Tonnes", **DARK)
        st.plotly_chart(fig, use_container_width=True)
    with col_b:
        fig = px.bar(df_cult.sort_values("valeur_export_usd"),
            x="valeur_export_usd", y="culture", orientation="h",
            color="valeur_export_usd", color_continuous_scale="Blues",
            title="Valeur des exportations (USD)",
            labels={"valeur_export_usd":"Valeur export (USD)","culture":"Culture"}, text="valeur_export_usd")
        fig.update_traces(texttemplate="%{text:,.0f} $", textposition="outside")
        st.plotly_chart(dark_fig(fig), use_container_width=True)

    df_cult["balance"] = df_cult["export_t"] - df_cult["import_t"]
    fig = px.bar(df_cult.sort_values("balance"), x="culture", y="balance",
        color="balance", color_continuous_scale="RdYlGn",
        title="Balance commerciale (Export − Import)",
        labels={"balance":"Balance (t)","culture":"Culture"}, text="balance")
    fig.update_traces(texttemplate="%{text:,.0f}", textposition="outside")
    fig.add_hline(y=0, line_color="#8b949e", line_width=1)
    st.plotly_chart(dark_fig(fig), use_container_width=True)

# ── TAB 6 ─────────────────────────────────────────────────────────────────────
with tab6:
    col_a, col_b = st.columns(2)
    with col_a:
        fig = px.bar(df_reg.sort_values("rendement"),
            x="rendement", y="region", orientation="h",
            color="vulnerabilite", color_continuous_scale="RdYlGn_r",
            title="Rendement par région (couleur = vulnérabilité)",
            labels={"rendement":"Rendement (kg/ha)","region":"Région"})
        st.plotly_chart(dark_fig(fig), use_container_width=True)
    with col_b:
        fig = px.scatter(df_reg, x="irrigation_pct", y="rendement",
            size="production_t", color="stress_hydrique",
            hover_name="region", color_continuous_scale="RdYlGn_r",
            title="Irrigation vs Rendement (taille = production)",
            labels={"irrigation_pct":"Irrigation (%)","rendement":"Rendement (kg/ha)"})
        st.plotly_chart(dark_fig(fig), use_container_width=True)

    col_c, col_d = st.columns(2)
    with col_c:
        fig = px.bar(df_reg.sort_values("cout_intrant"),
            x="cout_intrant", y="region", orientation="h",
            color="cout_intrant", color_continuous_scale="YlOrRd",
            title="Coût moyen des intrants par région (Ar/ha)",
            labels={"cout_intrant":"Coût (Ar/ha)","region":"Région"})
        st.plotly_chart(dark_fig(fig), use_container_width=True)
    with col_d:
        if not df_zone.empty:
            fig = px.bar(df_zone.sort_values("rendement"),
                x="rendement", y="zone", orientation="h",
                color="stress_h", color_continuous_scale="RdYlGn_r",
                title="Rendement par zone climatique",
                labels={"rendement":"Rendement (kg/ha)","zone":"Zone"})
            st.plotly_chart(dark_fig(fig), use_container_width=True)

# ── TAB 7 ─────────────────────────────────────────────────────────────────────
with tab7:
    COLS = [
        "culture","prix_prod","prix_marche","ecart_prix",
        "rendement","production_t","superficie_ha",
        "biomasse_fraiche","biomasse_seche","hauteur_cm",
        "stress_hydrique","stress_thermique",
        "germination_pct","chlorophylle","teneur_eau_pct",
        "export_t","import_t","valeur_export_usd","cout_intrant",
    ]
    cols_ok = [c for c in COLS if c in df_cult.columns]
    st.dataframe(
        df_cult[cols_ok].style
            .background_gradient(subset=["stress_hydrique","stress_thermique"], cmap="OrRd")
            .background_gradient(subset=["rendement"], cmap="Greens")
            .background_gradient(subset=["germination_pct"], cmap="YlGn")
            .format({
                "prix_prod":"{:,.0f}","prix_marche":"{:,.0f}","ecart_prix":"{:,.0f}",
                "rendement":"{:,.1f}","production_t":"{:,.0f}","biomasse_fraiche":"{:.2f}",
                "stress_hydrique":"{:.3f}","stress_thermique":"{:.3f}",
                "germination_pct":"{:.1f}","valeur_export_usd":"{:,.0f}","cout_intrant":"{:,.0f}",
            }),
        use_container_width=True, height=400,
    )
    csv = df_cult.drop(columns=["_annees"], errors="ignore").to_csv(index=False).encode("utf-8")
    st.download_button("📥 Exporter CSV complet", csv, "analyse_agricole.csv", "text/csv")
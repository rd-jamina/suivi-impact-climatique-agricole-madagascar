"""
pages/analyse_climatique.py — version améliorée
Mode sombre premium · Filtres dans la page · KPI avec delta · 5 onglets
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from es_client.search import ES_INDEX, get_es_client

st.set_page_config(page_title="Analyse climatique", layout="wide")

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

/* Header */
.page-header {
    background: linear-gradient(135deg, #0d1117 0%, #0f1923 100%);
    border: 1px solid #1c2a3a; border-radius: 12px;
    padding: 1.4rem 2rem; margin-bottom: 1.5rem;
}
.page-header h1 {
    font-family: 'Syne', sans-serif; font-size: 1.6rem;
    font-weight: 800; color: #e6edf3; margin: 0 0 0.3rem 0;
}
.page-header p { color: #58a6ff; font-size: 0.88rem; margin: 0; }

/* Filter box */
.filter-box {
    background: #0d1117; border: 1px solid #1c2a3a;
    border-radius: 10px; padding: 1.2rem 1.4rem; margin-bottom: 1.4rem;
}
.filter-label {
    font-size: 0.72rem; font-weight: 700; text-transform: uppercase;
    letter-spacing: 1px; color: #58a6ff; margin: 0 0 0.5rem 0;
}

/* KPI */
div[data-testid="metric-container"] {
    background: #0d1117 !important; border: 1px solid #1c2a3a !important;
    border-radius: 10px !important; padding: 0.8rem 1rem !important;
    transition: border-color 0.2s !important;
}
div[data-testid="metric-container"]:hover { border-color: #58a6ff !important; }
div[data-testid="metric-container"] label {
    color: #8b949e !important; font-size: 0.72rem !important;
    font-weight: 700 !important; text-transform: uppercase !important;
    letter-spacing: 0.8px !important;
}
div[data-testid="metric-container"] [data-testid="stMetricValue"] {
    color: #e6edf3 !important; font-family: 'Syne', sans-serif !important; font-weight: 700 !important;
}
div[data-testid="metric-container"] [data-testid="stMetricDelta"] svg { display: none !important; }
[data-testid="stMetricDeltaColorNormal"]  { color: #3fb950 !important; }
[data-testid="stMetricDeltaColorInverse"] { color: #f85149 !important; }

/* Boutons */
div[data-testid="stButton"] > button {
    background: #161d27 !important; color: #e6edf3 !important;
    border: 1px solid #1c2a3a !important; border-radius: 8px !important;
    font-weight: 600 !important; transition: all 0.2s !important;
}
div[data-testid="stButton"] > button:hover {
    border-color: #58a6ff !important; color: #58a6ff !important;
}

/* Tabs */
button[data-baseweb="tab"] {
    background: transparent !important; color: #8b949e !important;
    border-bottom: 2px solid #1c2a3a !important;
    font-family: 'DM Sans', sans-serif !important; font-weight: 500 !important;
}
button[data-baseweb="tab"][aria-selected="true"] {
    color: #58a6ff !important; border-bottom: 2px solid #58a6ff !important;
}

/* Expander */
[data-testid="stExpander"] {
    background: #0d1117 !important; border: 1px solid #1c2a3a !important; border-radius: 8px !important;
}

/* Alerts */
[data-testid="stInfo"]    { background: #071520 !important; border-left: 4px solid #58a6ff; }
[data-testid="stWarning"] { background: #1a1400 !important; border-left: 4px solid #e3b341; }

/* Download */
[data-testid="stDownloadButton"] > button {
    background: #0d1117 !important; color: #58a6ff !important;
    border: 1px solid #1c2a3a !important; border-radius: 8px !important;
}

/* Divider */
hr { border-color: #1c2a3a !important; }
#MainMenu, footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="page-header">
    <h1>Analyse climatique — Madagascar</h1>
    <p>Températures · Précipitations · Sécheresse · Vulnérabilité par région et par période</p>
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
    resp = es.search(index=ES_INDEX, body={
        "size": 0,
        "aggs": {
            "regions":   {"terms": {"field": "region",    "size": 50}},
            "annee_min": {"min":   {"field": "annee"}},
            "annee_max": {"max":   {"field": "annee"}},
        }
    })
    a = resp["aggregations"]
    return {
        "regions":   sorted([b["key"] for b in a["regions"]["buckets"]]),
        "annee_min": int(a["annee_min"]["value"] or 2018),
        "annee_max": int(a["annee_max"]["value"] or 2024),
    }

try:
    OPT = get_options()
except Exception as e:
    st.error(f"Erreur options : {e}")
    st.stop()

# ── Defaults session state ────────────────────────────────────────────────────
DEFAULTS = dict(
    ac_regions = OPT["regions"][:3] if len(OPT["regions"]) >= 3 else OPT["regions"],
    ac_annees  = (OPT["annee_min"], OPT["annee_max"]),
)
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ── Panneau filtres inline ────────────────────────────────────────────────────
st.markdown('<div class="filter-box">', unsafe_allow_html=True)
st.markdown('<div class="filter-label">Filtres</div>', unsafe_allow_html=True)

fc1, fc2, fc3, fc4 = st.columns([3, 2, 1, 1])
with fc1:
    st.session_state.ac_regions = st.multiselect(
        "Régions", OPT["regions"],
        default=[r for r in st.session_state.ac_regions if r in OPT["regions"]],
        key="_w_regions"
    )
with fc2:
    st.session_state.ac_annees = st.slider(
        "Période", OPT["annee_min"], OPT["annee_max"],
        (st.session_state.ac_annees[0], st.session_state.ac_annees[1]),
        key="_w_annees"
    )
with fc3:
    apply = st.button("Lancer", use_container_width=True)
with fc4:
    reset = st.button("Réinitialiser", use_container_width=True)

st.markdown('</div>', unsafe_allow_html=True)

# ── Reset ─────────────────────────────────────────────────────────────────────
if reset:
    for k, v in DEFAULTS.items():
        st.session_state[k] = v
    st.session_state.pop("ac_active", None)
    st.rerun()

if apply:
    if not st.session_state.ac_regions:
        st.warning("Sélectionnez au moins une région.")
        st.stop()
    st.session_state["ac_active"] = {k: st.session_state[k] for k in DEFAULTS}

if "ac_active" not in st.session_state:
    st.info("Sélectionnez vos filtres puis cliquez sur **Lancer**.")
    st.stop()

af = st.session_state["ac_active"]
if not af["ac_regions"]:
    st.warning("Sélectionnez au moins une région.")
    st.stop()

# ── Requête Elasticsearch ─────────────────────────────────────────────────────
@st.cache_data(ttl=300)
def get_donnees(regions, annee_debut, annee_fin):
    resp = es.search(index=ES_INDEX, body={
        "size": 0,
        "query": {"bool": {"filter": [
            {"terms": {"region": list(regions)}},
            {"range": {"annee":  {"gte": annee_debut, "lte": annee_fin}}},
        ]}},
        "aggs": {
            "par_region_annee": {
                "multi_terms": {"terms": [{"field": "region"}, {"field": "annee"}]},
                "aggs": {
                    "temp_moy":     {"avg": {"field": "temperature_moy_c"}},
                    "temp_max":     {"max": {"field": "temperature_max_c"}},
                    "temp_min":     {"min": {"field": "temperature_min_c"}},
                    "precip_moy":   {"avg": {"field": "precipitation_mm"}},
                    "humidite":     {"avg": {"field": "humidite_pct"}},
                    "vent":         {"avg": {"field": "vitesse_vent_kmh"}},
                    "secheresse":   {"avg": {"field": "indice_secheresse"}},
                    "stress_h":     {"avg": {"field": "stress_hydrique"}},
                    "stress_t":     {"avg": {"field": "stress_thermique"}},
                    "vulnerabilite":{"avg": {"field": "indice_vulnerabilite_climatique"}},
                }
            },
            "par_trimestre": {
                "multi_terms": {"terms": [{"field": "annee"}, {"field": "trimestre"}]},
                "aggs": {
                    "precip_moy": {"avg": {"field": "precipitation_mm"}},
                    "temp_moy":   {"avg": {"field": "temperature_moy_c"}},
                    "stress_h":   {"avg": {"field": "stress_hydrique"}},
                    "secheresse": {"avg": {"field": "indice_secheresse"}},
                }
            },
            # KPI delta : année N vs année N-1
            "annee_max_agg": {"max": {"field": "annee"}},
        }
    })

    agg = resp["aggregations"]
    rows, rows_trim = [], []

    for b in agg["par_region_annee"]["buckets"]:
        k = b["key"]
        rows.append({
            "region":       k[0], "annee": k[1],
            "temp_moy":     round(b["temp_moy"]["value"]      or 0, 2),
            "temp_max":     round(b["temp_max"]["value"]      or 0, 2),
            "temp_min":     round(b["temp_min"]["value"]      or 0, 2),
            "precip_moy":   round(b["precip_moy"]["value"]    or 0, 1),
            "humidite":     round(b["humidite"]["value"]      or 0, 1),
            "vent":         round(b["vent"]["value"]          or 0, 1),
            "secheresse":   round(b["secheresse"]["value"]    or 0, 3),
            "stress_h":     round(b["stress_h"]["value"]      or 0, 3),
            "stress_t":     round(b["stress_t"]["value"]      or 0, 3),
            "vulnerabilite":round(b["vulnerabilite"]["value"] or 0, 3),
        })

    for b in agg["par_trimestre"]["buckets"]:
        k = b["key"]
        rows_trim.append({
            "annee":      int(k[0]),
            "trimestre":  f"T{int(k[1])}",
            "precip_moy": round(b["precip_moy"]["value"] or 0, 1),
            "temp_moy":   round(b["temp_moy"]["value"]   or 0, 2),
            "stress_h":   round(b["stress_h"]["value"]   or 0, 3),
            "secheresse": round(b["secheresse"]["value"] or 0, 3),
        })

    df      = pd.DataFrame(rows)
    df_trim = pd.DataFrame(rows_trim)
    if not df.empty:
        df["amplitude"] = (df["temp_max"] - df["temp_min"]).round(2)
    return df, df_trim

df, df_trim = get_donnees(
    tuple(af["ac_regions"]),
    af["ac_annees"][0], af["ac_annees"][1]
)

if df.empty:
    st.warning("Aucune donnée pour cette sélection — élargissez les filtres.")
    st.stop()

# ── KPIs avec delta année précédente ─────────────────────────────────────────
annee_max = int(df["annee"].max())
annee_prec = annee_max - 1

def kpi_delta(col, fmt=".1f"):
    """Calcule valeur actuelle et delta vs année précédente."""
    curr = df[df["annee"] == annee_max][col].mean()
    prev = df[df["annee"] == annee_prec][col].mean()
    delta = round(curr - prev, 3) if not pd.isna(prev) else None
    val   = f"{curr:{fmt}}"
    return val, delta

v_temp,  d_temp  = kpi_delta("temp_moy",     ".1f")
v_tmax,  _       = kpi_delta("temp_max",     ".1f")
v_prec,  d_prec  = kpi_delta("precip_moy",   ".0f")
v_sech,  d_sech  = kpi_delta("secheresse",   ".3f")
v_vuln,  d_vuln  = kpi_delta("vulnerabilite",".3f")

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Température moy.",   f"{v_temp} °C",
          delta=f"{d_temp:+.2f} vs {annee_prec}" if d_temp else None)
c2.metric("Temp. max record",   f"{v_tmax} °C")
c3.metric("Précipitations moy.",f"{v_prec} mm",
          delta=f"{d_prec:+.0f} vs {annee_prec}" if d_prec else None)
c4.metric("Sécheresse moy.",    v_sech,
          delta=f"{d_sech:+.3f} vs {annee_prec}" if d_sech else None,
          delta_color="inverse")
c5.metric("Vulnérabilité moy.", v_vuln,
          delta=f"{d_vuln:+.3f} vs {annee_prec}" if d_vuln else None,
          delta_color="inverse")

st.markdown("---")

# ── Onglets ───────────────────────────────────────────────────────────────────
BG = dict(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
          font_color="#c9d1d9", title_font_color="#e6edf3")

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "Températures",
    "Précipitations",
    "Sécheresse & Stress",
    "Heatmap trimestrielle",
    "Vulnérabilité & Radar",
])

# ── TAB 1 : Températures ──────────────────────────────────────────────────────
with tab1:
    fig = px.line(
        df.sort_values(["region","annee"]),
        x="annee", y="temp_moy", color="region", markers=True,
        title="Température moyenne par région",
        labels={"temp_moy":"Temp. (°C)","annee":"Année"}
    )
    fig.update_layout(hovermode="x unified", **BG)
    st.plotly_chart(fig, use_container_width=True)

    ca, cb = st.columns(2)
    with ca:
        fig2 = px.bar(
            df.groupby("region")["amplitude"].mean().reset_index().sort_values("amplitude"),
            x="amplitude", y="region", orientation="h",
            title="Amplitude thermique par région (Tmax − Tmin)",
            color="amplitude", color_continuous_scale="RdYlBu_r",
            labels={"amplitude":"Amplitude (°C)","region":"Région"}
        )
        fig2.update_layout(**BG)
        st.plotly_chart(fig2, use_container_width=True)

    with cb:
        fig3 = px.scatter(
            df, x="temp_moy", y="humidite", color="region",
            hover_data=["annee"], trendline="ols",
            title="Température vs Humidité",
            labels={"temp_moy":"Temp. moy. (°C)","humidite":"Humidité (%)"}
        )
        fig3.update_layout(**BG)
        st.plotly_chart(fig3, use_container_width=True)

# ── TAB 2 : Précipitations ────────────────────────────────────────────────────
with tab2:
    fig = px.bar(
        df.sort_values(["region","annee"]),
        x="annee", y="precip_moy", color="region", barmode="group",
        title="Précipitations moyennes par région",
        labels={"precip_moy":"Précip. (mm)","annee":"Année"}
    )
    fig.update_layout(**BG)
    st.plotly_chart(fig, use_container_width=True)

    ca, cb = st.columns(2)
    with ca:
        fig2 = px.scatter(
            df, x="precip_moy", y="secheresse", color="region",
            trendline="ols",
            title="Précipitations vs Sécheresse",
            labels={"precip_moy":"Précip. (mm)","secheresse":"Sécheresse"}
        )
        fig2.update_layout(**BG)
        st.plotly_chart(fig2, use_container_width=True)

    with cb:
        fig3 = px.line(
            df.sort_values(["region","annee"]),
            x="annee", y="humidite", color="region", markers=True,
            title="Humidité relative (%)",
            labels={"humidite":"Humidité (%)","annee":"Année"}
        )
        fig3.update_layout(hovermode="x unified", **BG)
        st.plotly_chart(fig3, use_container_width=True)

# ── TAB 3 : Sécheresse & Stress ──────────────────────────────────────────────
with tab3:
    fig = px.line(
        df.sort_values(["region","annee"]),
        x="annee", y="secheresse", color="region", markers=True,
        title="Indice de sécheresse par région (0 = humide · 1 = sec)",
        labels={"secheresse":"Sécheresse","annee":"Année"}
    )
    fig.add_hline(y=0.6, line_dash="dash", line_color="#f85149",
                  annotation_text="Seuil critique (0.6)")
    fig.update_layout(hovermode="x unified", **BG)
    st.plotly_chart(fig, use_container_width=True)

    ca, cb = st.columns(2)
    with ca:
        fig2 = px.scatter(
            df, x="stress_h", y="stress_t", color="region",
            size="vulnerabilite", hover_data=["annee"],
            title="Stress hydrique vs Stress thermique",
            labels={"stress_h":"Stress hydrique","stress_t":"Stress thermique"}
        )
        fig2.add_hline(y=0.7, line_dash="dash", line_color="#f85149",
                       annotation_text="Seuil T.")
        fig2.add_vline(x=0.7, line_dash="dash", line_color="#e3b341",
                       annotation_text="Seuil H.")
        fig2.update_layout(**BG)
        st.plotly_chart(fig2, use_container_width=True)

    with cb:
        pivot_stress = df.groupby("region")[["stress_h","stress_t"]].mean().reset_index()
        fig3 = px.bar(
            pivot_stress.melt(id_vars="region", var_name="type", value_name="valeur"),
            x="region", y="valeur", color="type", barmode="group",
            title="Stress moyen par région",
            labels={"valeur":"Valeur","region":"Région","type":"Type"},
            color_discrete_map={"stress_h":"#58a6ff","stress_t":"#f85149"}
        )
        fig3.update_layout(**BG)
        st.plotly_chart(fig3, use_container_width=True)

# ── TAB 4 : Heatmap trimestrielle ────────────────────────────────────────────
with tab4:
    if not df_trim.empty:
        metrique = st.selectbox(
            "Indicateur",
            ["precip_moy","temp_moy","stress_h","secheresse"],
            format_func=lambda x: {
                "precip_moy": "Précipitations (mm)",
                "temp_moy":   "Température (°C)",
                "stress_h":   "Stress hydrique",
                "secheresse": "Sécheresse",
            }[x]
        )
        palette = {"precip_moy":"Blues","temp_moy":"RdYlBu_r",
                   "stress_h":"OrRd","secheresse":"YlOrRd"}
        pivot = df_trim.pivot_table(
            index="trimestre", columns="annee",
            values=metrique, aggfunc="mean"
        )
        fig_h = px.imshow(
            pivot,
            title=f"Heatmap trimestrielle — {metrique}",
            color_continuous_scale=palette[metrique],
            labels={"x":"Année","y":"Trimestre","color":"Valeur"},
            aspect="auto",
        )
        fig_h.update_layout(**BG)
        st.plotly_chart(fig_h, use_container_width=True)
    else:
        st.info("Données trimestrielles non disponibles.")

# ── TAB 5 : Vulnérabilité & Radar ────────────────────────────────────────────
with tab5:
    ca, cb = st.columns(2)
    with ca:
        fig = px.line(
            df.sort_values(["region","annee"]),
            x="annee", y="vulnerabilite", color="region", markers=True,
            title="Vulnérabilité climatique par région",
            labels={"vulnerabilite":"Vulnérabilité","annee":"Année"}
        )
        fig.add_hline(y=0.6, line_dash="dash", line_color="#f85149",
                      annotation_text="Seuil alerte (0.6)")
        fig.update_layout(hovermode="x unified", **BG)
        st.plotly_chart(fig, use_container_width=True)

        # Bubble : Temp vs Précip
        pivot2 = df.groupby("region")[
            ["temp_moy","precip_moy","secheresse","vulnerabilite"]
        ].mean().reset_index()
        fig2 = px.scatter(
            pivot2, x="temp_moy", y="precip_moy",
            size="vulnerabilite", color="secheresse",
            hover_name="region", color_continuous_scale="RdYlGn_r",
            title="Température vs Précipitations (taille = vulnérabilité)",
            labels={"temp_moy":"Temp. (°C)","precip_moy":"Précip. (mm)"}
        )
        fig2.update_layout(**BG)
        st.plotly_chart(fig2, use_container_width=True)

    with cb:
        # Radar chart
        pivot_r = df.groupby("region")[
            ["secheresse","stress_h","stress_t","vulnerabilite"]
        ].mean().reset_index()
        cats = ["Sécheresse","Stress H.","Stress T.","Vulnérabilité"]
        fig_r = go.Figure()
        for _, row in pivot_r.iterrows():
            vals = [row["secheresse"],row["stress_h"],row["stress_t"],row["vulnerabilite"]]
            vals.append(vals[0])
            fig_r.add_trace(go.Scatterpolar(
                r=vals, theta=cats + [cats[0]],
                fill="toself", name=row["region"], opacity=0.65
            ))
        fig_r.update_layout(
            polar=dict(
                bgcolor="#0d1117",
                radialaxis=dict(visible=True, range=[0,1],
                               gridcolor="#1c2a3a", linecolor="#1c2a3a",
                               tickfont=dict(color="#8b949e")),
                angularaxis=dict(gridcolor="#1c2a3a",
                                 tickfont=dict(color="#c9d1d9"))
            ),
            title="Radar de risque climatique par région",
            paper_bgcolor="rgba(0,0,0,0)",
            font_color="#c9d1d9",
            title_font_color="#e6edf3",
            legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#c9d1d9"))
        )
        st.plotly_chart(fig_r, use_container_width=True)

# ── Données brutes ────────────────────────────────────────────────────────────
st.markdown("---")
with st.expander("Données brutes"):
    st.dataframe(
        df.sort_values(["region","annee"]).rename(columns={
            "region":"Région","annee":"Année",
            "temp_moy":"Temp. moy.","temp_max":"Temp. max","temp_min":"Temp. min",
            "precip_moy":"Précip.","humidite":"Humidité (%)","vent":"Vent (km/h)",
            "secheresse":"Sécheresse","stress_h":"Stress H.","stress_t":"Stress T.",
            "vulnerabilite":"Vulnérabilité","amplitude":"Amplitude (°C)",
        }),
        use_container_width=True
    )
    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button("Exporter CSV", csv, "analyse_climatique.csv", "text/csv")





    
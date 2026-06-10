"""
pages/cartographie.py
Carte climatique Madagascar — filtres essentiels uniquement.
Filtres conservés : annee, region, culture, trimestre, vulnerabilite
Filtres supprimés : stade, zone_agro, type_sol, qualite, marche, altitude, rendement
"""

import streamlit as st
import pandas as pd
import folium
from folium.plugins import HeatMap, MarkerCluster
from streamlit_folium import st_folium
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from es_client.search import get_es_client, ES_INDEX

st.set_page_config(page_title="Cartographie", layout="wide")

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
    letter-spacing: 1px; color: #58a6ff; margin: 0 0 0.6rem 0;
}

div[data-testid="metric-container"] {
    background: #0d1117 !important; border: 1px solid #1c2a3a !important;
    border-radius: 10px !important; padding: 0.8rem 1rem !important;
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

[data-testid="stDownloadButton"] > button {
    background: #0d1117 !important; color: #58a6ff !important;
    border: 1px solid #1c2a3a !important; border-radius: 8px !important;
}
[data-testid="stExpander"] { background: #0d1117 !important; border: 1px solid #1c2a3a !important; border-radius: 8px !important; }
[data-testid="stInfo"]    { background: #071520 !important; border-left: 4px solid #58a6ff; }
[data-testid="stWarning"] { background: #1a1400 !important; border-left: 4px solid #e3b341; }
hr { border-color: #1c2a3a !important; }
#MainMenu, footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="page-header">
    <h1>Cartographie climatique — Madagascar</h1>
    <p>Heatmap · Clustering · Marqueurs individuels par région et par indicateur</p>
</div>
""", unsafe_allow_html=True)

# ── Connexion ─────────────────────────────────────────────────────────────────
try:
    es = get_es_client()
except Exception as e:
    st.error(f"Connexion Elasticsearch impossible : {e}")
    st.stop()

# ── Chargement données (champs essentiels uniquement) ─────────────────────────
@st.cache_data(ttl=300)
def load_geo_data():
    resp = es.search(index=ES_INDEX, body={
        "size": 10000,
        "_source": [
            "region", "location", "culture", "annee", "trimestre",
            "type_zone_climatique",
            "temperature_moy_c", "precipitation_mm", "humidite_pct",
            "indice_vulnerabilite_climatique", "stress_hydrique",
            "stress_thermique", "indice_secheresse",
        ]
    })
    rows = []
    for hit in resp["hits"]["hits"]:
        doc = hit["_source"]
        loc = doc.get("location")
        if not loc:
            continue
        try:
            if isinstance(loc, str):
                lat, lon = map(float, loc.split(","))
            elif isinstance(loc, dict):
                lat, lon = float(loc["lat"]), float(loc["lon"])
            else:
                continue
            rows.append({
                "region":       doc.get("region", ""),
                "lat":          lat,
                "lon":          lon,
                "culture":      doc.get("culture", ""),
                "annee":        doc.get("annee"),
                "trimestre":    doc.get("trimestre", ""),
                "zone_clim":    doc.get("type_zone_climatique", ""),
                "temperature":  doc.get("temperature_moy_c",              0) or 0,
                "precipitation":doc.get("precipitation_mm",                0) or 0,
                "humidite":     doc.get("humidite_pct",                    0) or 0,
                "vulnerabilite":doc.get("indice_vulnerabilite_climatique", 0) or 0,
                "stress_h":     doc.get("stress_hydrique",                 0) or 0,
                "stress_t":     doc.get("stress_thermique",                0) or 0,
                "secheresse":   doc.get("indice_secheresse",               0) or 0,
            })
        except Exception:
            pass
    return pd.DataFrame(rows)

df_all = load_geo_data()

if df_all.empty:
    st.warning("Aucune donnée géographique trouvée.")
    st.stop()

# ── Defaults session state ────────────────────────────────────────────────────
annees_dispo = sorted(df_all["annee"].dropna().unique(), reverse=True)
DEFAULTS = dict(
    f_annee    = annees_dispo[0],
    f_region   = "Toutes",
    f_culture  = "Toutes",
    f_trimestre= "Tous",
    f_zone_clim= "Toutes",
    f_vuln_min = 0.0,
    f_vuln_max = 1.0,
)
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ── Panneau filtres ───────────────────────────────────────────────────────────
st.markdown('<div class="filter-box">', unsafe_allow_html=True)
st.markdown('<div class="filter-label">Filtres</div>', unsafe_allow_html=True)

# Ligne 1 : filtres catégoriels
fc1, fc2, fc3, fc4, fc5 = st.columns(5)
with fc1:
    st.session_state.f_annee = st.selectbox(
        "Année", annees_dispo,
        index=annees_dispo.index(st.session_state.f_annee) if st.session_state.f_annee in annees_dispo else 0,
        key="_f_annee"
    )
with fc2:
    regions = ["Toutes"] + sorted(df_all["region"].dropna().unique())
    st.session_state.f_region = st.selectbox(
        "Région", regions,
        index=regions.index(st.session_state.f_region) if st.session_state.f_region in regions else 0,
        key="_f_region"
    )
with fc3:
    cultures = ["Toutes"] + sorted(df_all["culture"].dropna().unique())
    st.session_state.f_culture = st.selectbox(
        "Culture", cultures,
        index=cultures.index(st.session_state.f_culture) if st.session_state.f_culture in cultures else 0,
        key="_f_culture"
    )
with fc4:
    trimestres = ["Tous"] + sorted(df_all["trimestre"].dropna().unique())
    st.session_state.f_trimestre = st.selectbox(
        "Trimestre", trimestres,
        index=trimestres.index(st.session_state.f_trimestre) if st.session_state.f_trimestre in trimestres else 0,
        key="_f_trimestre"
    )
with fc5:
    zones_clim = ["Toutes"] + sorted(df_all["zone_clim"].dropna().unique())
    st.session_state.f_zone_clim = st.selectbox(
        "Zone climatique", zones_clim,
        index=zones_clim.index(st.session_state.f_zone_clim) if st.session_state.f_zone_clim in zones_clim else 0,
        key="_f_zone_clim"
    )

# Ligne 2 : vulnérabilité
fv1, fv2 = st.columns([2, 6])
with fv1:
    st.session_state.f_vuln_min, st.session_state.f_vuln_max = st.slider(
        "Vulnérabilité climatique", 0.0, 1.0,
        (st.session_state.f_vuln_min, st.session_state.f_vuln_max),
        step=0.05, key="_f_vuln"
    )

# Boutons
bb1, bb2, *_ = st.columns([1.2, 1, 6])
apply_clicked = bb1.button("Appliquer", use_container_width=True)
reset_clicked = bb2.button("Réinitialiser", use_container_width=True)
st.markdown('</div>', unsafe_allow_html=True)

# ── Reset ─────────────────────────────────────────────────────────────────────
if reset_clicked:
    for k, v in DEFAULTS.items():
        st.session_state[k] = v
    st.session_state.pop("active_filters", None)
    st.rerun()

if apply_clicked or "active_filters" not in st.session_state:
    st.session_state.active_filters = {k: st.session_state[k] for k in DEFAULTS}

af = st.session_state.active_filters

# ── Filtrage DataFrame ────────────────────────────────────────────────────────
df = df_all[df_all["annee"] == af["f_annee"]].copy()
if af["f_region"]    != "Toutes": df = df[df["region"]    == af["f_region"]]
if af["f_culture"]   != "Toutes": df = df[df["culture"]   == af["f_culture"]]
if af["f_trimestre"] != "Tous":   df = df[df["trimestre"] == af["f_trimestre"]]
if af["f_zone_clim"] != "Toutes": df = df[df["zone_clim"] == af["f_zone_clim"]]
df = df[df["vulnerabilite"].between(af["f_vuln_min"], af["f_vuln_max"])]

if df.empty:
    st.warning("Aucune donnée pour cette sélection — élargissez les filtres.")
    st.stop()

# ── Options carte (sidebar) ───────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### Options carte")

    couche = st.selectbox("Indicateur affiché", [
        "vulnerabilite", "stress_h", "stress_t",
        "temperature", "precipitation", "secheresse"
    ], format_func=lambda x: {
        "vulnerabilite": "Vulnérabilité",
        "stress_h":      "Stress hydrique",
        "stress_t":      "Stress thermique",
        "temperature":   "Température (°C)",
        "precipitation": "Précipitations (mm)",
        "secheresse":    "Sécheresse",
    }[x])

    st.markdown("---")
    afficher_heatmap = st.checkbox("Heatmap",               value=True)
    afficher_cluster = st.checkbox("Clustering marqueurs",  value=True)
    afficher_markers = st.checkbox("Marqueurs individuels", value=False)
    rayon_heatmap    = st.slider("Rayon heatmap", 10, 50, 25)

    st.markdown("---")
    st.caption(f"Année : **{af['f_annee']}**")
    st.caption(f"Région : **{af['f_region']}**")
    st.caption(f"Culture : **{af['f_culture']}**")
    n_total = len(df_all[df_all["annee"] == af["f_annee"]])
    st.caption(f"Résultats : **{len(df):,}** / {n_total:,}")

# ── KPIs ──────────────────────────────────────────────────────────────────────
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Observations",   f"{len(df):,}")
c2.metric("Régions",        df["region"].nunique())
c3.metric("Cultures",       df["culture"].nunique())
c4.metric("Temp. moyenne",  f"{df['temperature'].mean():.1f} °C")
c5.metric("Vulnérabilité",  f"{df['vulnerabilite'].mean():.2f}")
st.markdown("---")

# ── Carte + statistiques ──────────────────────────────────────────────────────
col_carte, col_stats = st.columns([3, 1])

LABEL_COUCHE = {
    "vulnerabilite": "Vulnérabilité",
    "stress_h":      "Stress hydrique",
    "stress_t":      "Stress thermique",
    "temperature":   "Temp. (°C)",
    "precipitation": "Précip. (mm)",
    "secheresse":    "Sécheresse",
}

with col_carte:
    carte = folium.Map(location=[-19.5, 46.5], zoom_start=6, tiles="CartoDB positron")
    max_val = df[couche].max() or 1

    # Heatmap
    if afficher_heatmap:
        heat_data = [[r["lat"], r["lon"], r[couche] / max_val]
                     for _, r in df.iterrows()]
        HeatMap(
            heat_data, radius=rayon_heatmap, blur=20,
            gradient={"0.3": "blue", "0.6": "lime", "1": "red"}
        ).add_to(carte)

    # Clustering
    if afficher_cluster:
        cluster = MarkerCluster(name="Observations").add_to(carte)
        for _, row in df.iterrows():
            val    = row[couche]
            couleur = "red" if val > 0.7 else "orange" if val > 0.4 else "green"
            popup_html = f"""
            <div style='font-family:sans-serif;min-width:190px;font-size:13px'>
                <b style='font-size:14px'>{row['region']}</b>
                <hr style='margin:4px 0'>
                <table style='width:100%;border-collapse:collapse'>
                    <tr><td>Culture</td>     <td><b>{row['culture']}</b></td></tr>
                    <tr><td>Température</td> <td>{row['temperature']} °C</td></tr>
                    <tr><td>Précip.</td>     <td>{row['precipitation']} mm</td></tr>
                    <tr><td>Humidité</td>    <td>{row['humidite']} %</td></tr>
                    <tr><td>Stress H.</td>   <td>{row['stress_h']:.2f}</td></tr>
                    <tr><td>Stress T.</td>   <td>{row['stress_t']:.2f}</td></tr>
                    <tr><td>Sécheresse</td>  <td>{row['secheresse']:.2f}</td></tr>
                    <tr><td>Vulnérabilité</td><td>{row['vulnerabilite']:.2f}</td></tr>
                    <tr><td>Zone clim.</td>  <td>{row['zone_clim']}</td></tr>
                </table>
            </div>"""
            folium.CircleMarker(
                location=[row["lat"], row["lon"]],
                radius=max(5, val * 15),
                color=couleur, fill=True,
                fill_color=couleur, fill_opacity=0.65,
                popup=folium.Popup(popup_html, max_width=240),
                tooltip=f"{row['region']} — {LABEL_COUCHE[couche]} : {val:.2f}",
            ).add_to(cluster)

    # Marqueurs individuels
    elif afficher_markers:
        for _, row in df.iterrows():
            val    = row[couche]
            couleur = "red" if val > 0.7 else "orange" if val > 0.4 else "green"
            folium.CircleMarker(
                location=[row["lat"], row["lon"]],
                radius=6, color=couleur, fill=True,
                fill_color=couleur, fill_opacity=0.7,
                tooltip=f"{row['region']} — {LABEL_COUCHE[couche]} : {val:.2f}",
            ).add_to(carte)

    st_folium(carte, width="100%", height=600)

# ── Statistiques ──────────────────────────────────────────────────────────────
with col_stats:
    label = LABEL_COUCHE[couche]
    st.markdown(f"**{label}**")
    st.caption(f"Année {af['f_annee']} · {len(df):,} observations")

    top5 = (
        df.groupby("region")[couche].mean()
          .reset_index()
          .sort_values(couche, ascending=False)
          .head(5)
    )
    top5.columns = ["Région", label]
    st.markdown("**Top 5 régions critiques**")
    st.dataframe(top5.style.format({label: "{:.3f}"}),
                 use_container_width=True, hide_index=True)

    st.markdown("---")
    st.metric("Max",     f"{df[couche].max():.3f}")
    st.metric("Moyenne", f"{df[couche].mean():.3f}")
    st.metric("Min",     f"{df[couche].min():.3f}")

    st.markdown("---")
    st.markdown("**Légende**")
    st.markdown("Critique  > 0.7")
    st.markdown("Elevé     > 0.4")
    st.markdown("Faible    <= 0.4")

    st.markdown("---")
    n_crit = (df[couche] > 0.7).sum()
    n_elev = ((df[couche] > 0.4) & (df[couche] <= 0.7)).sum()
    n_faib = (df[couche] <= 0.4).sum()
    st.markdown(f"Critique : **{n_crit}**")
    st.markdown(f"Elevé    : **{n_elev}**")
    st.markdown(f"Faible   : **{n_faib}**")

    st.markdown("---")
    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Exporter CSV", csv,
        f"carto_{af['f_annee']}.csv", "text/csv",
        use_container_width=True,
    )

# ── Données brutes ────────────────────────────────────────────────────────────
st.markdown("---")
with st.expander("Données brutes"):
    st.dataframe(
        df[["region","annee","trimestre","culture","zone_clim",
            "temperature","precipitation","humidite",
            "vulnerabilite","stress_h","stress_t","secheresse"]].rename(columns={
            "region":"Région","annee":"Année","trimestre":"Trimestre",
            "culture":"Culture","zone_clim":"Zone clim.",
            "temperature":"Temp. (°C)","precipitation":"Précip. (mm)",
            "humidite":"Humidité (%)","vulnerabilite":"Vulnérabilité",
            "stress_h":"Stress H.","stress_t":"Stress T.","secheresse":"Sécheresse",
        }),
        use_container_width=True
    )
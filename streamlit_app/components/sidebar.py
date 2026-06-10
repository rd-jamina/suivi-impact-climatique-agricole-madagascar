"""
components/sidebar.py
---------------------
Sidebar réutilisable — importé dans chaque page.

Usage dans n'importe quelle page :
    from streamlit_app.components.sidebar import render_sidebar
    filtres = render_sidebar()
"""

import streamlit as st
from dotenv import load_dotenv
import os, sys

sys.path.append(os.path.join(os.path.dirname(__file__), "..", ".."))
from elasticsearch.search import get_es_client, ES_INDEX

load_dotenv()

# ── Options dynamiques depuis Elasticsearch ───────────────────────────────────
@st.cache_data(ttl=300)
def get_filter_options():
    """
    Récupère les valeurs disponibles dans l'index pour peupler
    les listes déroulantes des filtres. Mis en cache 5 minutes.
    """
    es = get_es_client()
    resp = es.search(index=ES_INDEX, body={
        "size": 0,
        "aggs": {
            "cultures":    {"terms": {"field": "culture",              "size": 50}},
            "regions":     {"terms": {"field": "region",               "size": 50}},
            "zones":       {"terms": {"field": "type_zone_climatique", "size": 20}},
            "stades":      {"terms": {"field": "stade_phenologique",   "size": 20}},
            "annee_min":   {"min":   {"field": "annee"}},
            "annee_max":   {"max":   {"field": "annee"}},
        }
    })
    a = resp["aggregations"]
    return {
        "cultures": [b["key"] for b in a["cultures"]["buckets"]],
        "regions":  [b["key"] for b in a["regions"]["buckets"]],
        "zones":    [b["key"] for b in a["zones"]["buckets"]],
        "stades":   [b["key"] for b in a["stades"]["buckets"]],
        "annee_min": int(a["annee_min"]["value"] or 2015),
        "annee_max": int(a["annee_max"]["value"] or 2023),
    }

# ── Statut connexion ──────────────────────────────────────────────────────────
@st.cache_data(ttl=60)
def get_connexion_status():
    try:
        es = get_es_client()
        info  = es.info()
        count = es.count(index=ES_INDEX)["count"]
        return {
            "ok":      True,
            "version": info["version"]["number"],
            "docs":    count,
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}

# ── Sidebar principale ────────────────────────────────────────────────────────
def render_sidebar(mode="recherche"):
    """
    Affiche la sidebar et retourne un dict de filtres selon le mode.

    Modes disponibles :
        "recherche"   → filtres complets (culture, région, temp, prix, stress)
        "climatique"  → filtres climatiques (régions, période, granularité)
        "agricole"    → filtres agricoles (cultures, période)
        "carte"       → filtres carte (couche, année)
        "accueil"     → statut uniquement, pas de filtres
    """
    opts = get_filter_options()
    conn = get_connexion_status()

    with st.sidebar:

        # ── Logo + titre ──────────────────────────────────────────────────────
        st.image(
            "https://upload.wikimedia.org/wikipedia/commons/b/bc/Flag_of_Madagascar.svg",
            width=60
        )
        st.markdown("## 🌿 Climatique MG")
        st.markdown("---")

        # ── Statut Elasticsearch ──────────────────────────────────────────────
        if conn["ok"]:
            st.success(f"✓ ES {conn['version']}")
            st.caption(f"Index : `{ES_INDEX}`")
            st.caption(f"**{conn['docs']:,}** documents")
        else:
            st.error("✗ Connexion échouée")
            st.caption(conn.get("error", ""))

        st.markdown("---")

        # ── Navigation ────────────────────────────────────────────────────────
        st.markdown("**📂 Navigation**")
        st.page_link("streamlit_app/app.py",                      label="🏠 Accueil")
        st.page_link("streamlit_app/pages/recherche.py",          label="🔍 Recherche")
        st.page_link("streamlit_app/pages/analyse_climatique.py", label="🌡️ Analyse climatique")
        st.page_link("streamlit_app/pages/analyse_agricole.py",   label="🌾 Analyse agricole")
        st.page_link("streamlit_app/pages/cartographie.py",       label="🗺️ Cartographie")
        st.markdown("---")

        # ── Filtres selon le mode ─────────────────────────────────────────────
        filtres = {}

        if mode == "accueil":
            return filtres

        st.markdown("**⚙️ Filtres**")

        # ── Filtres RECHERCHE ──────────────────────────────────────────────────
        if mode == "recherche":
            filtres["culture"] = st.selectbox(
                "🌾 Culture",
                ["Toutes"] + opts["cultures"]
            )
            filtres["region"] = st.selectbox(
                "📍 Région",
                ["Toutes"] + opts["regions"]
            )
            filtres["zone"] = st.selectbox(
                "🌍 Zone climatique",
                ["Toutes"] + opts["zones"]
            )
            st.markdown("**🌡️ Température (°C)**")
            filtres["temp_min"], filtres["temp_max"] = st.slider(
                "", -5.0, 45.0, (15.0, 35.0), step=0.5,
                key="temp_slider"
            )
            st.markdown("**🌧️ Précipitations max (mm)**")
            filtres["precip_max"] = st.slider(
                "", 0, 600, 300, step=10,
                key="precip_slider"
            )
            st.markdown("**💰 Prix producteur (Ariary/kg)**")
            filtres["prix_min"], filtres["prix_max"] = st.slider(
                "", 0, 10000, (500, 5000), step=100,
                key="prix_slider"
            )
            st.markdown("**💧 Stress hydrique min**")
            filtres["stress_min"] = st.slider(
                "", 0.0, 1.0, 0.0, step=0.05,
                key="stress_slider"
            )
            filtres["nb_resultats"] = st.selectbox(
                "📄 Nb résultats", [10, 20, 50, 100], index=1
            )

        # ── Filtres CLIMATIQUE ─────────────────────────────────────────────────
        elif mode == "climatique":
            filtres["regions"] = st.multiselect(
                "📍 Régions",
                opts["regions"],
                default=opts["regions"][:4]
            )
            filtres["annee_debut"], filtres["annee_fin"] = st.slider(
                "📅 Période",
                opts["annee_min"], opts["annee_max"],
                (opts["annee_min"], opts["annee_max"]),
                key="periode_clim"
            )
            filtres["granularite"] = st.radio(
                "📊 Granularité", ["Mensuelle", "Annuelle"], index=1
            )

        # ── Filtres AGRICOLE ───────────────────────────────────────────────────
        elif mode == "agricole":
            filtres["cultures"] = st.multiselect(
                "🌾 Cultures",
                opts["cultures"],
                default=opts["cultures"][:5]
            )
            filtres["annee_debut"], filtres["annee_fin"] = st.slider(
                "📅 Période",
                opts["annee_min"], opts["annee_max"],
                (opts["annee_min"], opts["annee_max"]),
                key="periode_agri"
            )
            filtres["stade"] = st.selectbox(
                "🌱 Stade phénologique",
                ["Tous"] + opts["stades"]
            )

        # ── Filtres CARTE ──────────────────────────────────────────────────────
        elif mode == "carte":
            filtres["couche"] = st.radio(
                "🗂️ Couche",
                [
                    "Indice de vulnérabilité",
                    "Stress hydrique",
                    "Stress thermique",
                    "Température moyenne",
                    "Précipitations",
                ]
            )
            filtres["annee"] = st.selectbox(
                "📅 Année",
                list(range(opts["annee_max"], opts["annee_min"] - 1, -1))
            )
            filtres["markers"]  = st.checkbox("📍 Marqueurs",  value=True)
            filtres["heatmap"]  = st.checkbox("🌡️ Heatmap",    value=True)

        st.markdown("---")
        st.caption("Projet IA & Big Data")

    return filtres
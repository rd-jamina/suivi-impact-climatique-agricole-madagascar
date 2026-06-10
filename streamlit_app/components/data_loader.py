"""
components/data_loader.py
--------------------------
Toutes les fonctions de chargement et d'agrégation Elasticsearch.
Importé par chaque page — évite la duplication de queries.

Usage dans n'importe quelle page :
    from streamlit_app.components.data_loader import (
        get_kpis, get_donnees_climatiques,
        get_donnees_agricoles, get_geo_data,
        recherche_multicritere_full,
    )
"""

import streamlit as st
import pandas as pd
import os, sys

sys.path.append(os.path.join(os.path.dirname(__file__), "..", ".."))
from elasticsearch.search import get_es_client, ES_INDEX

# ═══════════════════════════════════════════════════════════════════════════════
# KPI ACCUEIL
# ═══════════════════════════════════════════════════════════════════════════════

@st.cache_data(ttl=300)
def get_kpis():
    """
    Retourne les indicateurs clés pour la page d'accueil.
    Mis en cache 5 minutes.
    """
    es = get_es_client()
    resp = es.search(index=ES_INDEX, body={
        "size": 0,
        "aggs": {
            "nb_regions":     {"cardinality": {"field": "region"}},
            "nb_cultures":    {"cardinality": {"field": "culture"}},
            "temp_moy":       {"avg": {"field": "temperature_moy_c"}},
            "stress_moy":     {"avg": {"field": "stress_hydrique"}},
            "prix_moy":       {"avg": {"field": "prix_producteur_ariary_kg"}},
            "vulnerabilite":  {"avg": {"field": "indice_vulnerabilite_climatique"}},
            "total_docs":     {"value_count": {"field": "doc_id"}},
        }
    })
    a = resp["aggregations"]
    return {
        "regions":       a["nb_regions"]["value"],
        "cultures":      a["nb_cultures"]["value"],
        "temp":          round(a["temp_moy"]["value"] or 0, 1),
        "stress":        round(a["stress_moy"]["value"] or 0, 2),
        "prix":          round(a["prix_moy"]["value"] or 0, 0),
        "vulnerabilite": round(a["vulnerabilite"]["value"] or 0, 3),
        "total":         a["total_docs"]["value"],
    }


# ═══════════════════════════════════════════════════════════════════════════════
# RECHERCHE MULTI-CRITÈRES
# ═══════════════════════════════════════════════════════════════════════════════

@st.cache_data(ttl=60)
def recherche_multicritere_full(
    culture="Toutes",
    region="Toutes",
    zone="Toutes",
    temp_min=0.0,
    temp_max=45.0,
    precip_max=600,
    prix_min=0,
    prix_max=10000,
    stress_min=0.0,
    nb_resultats=20,
):
    """
    Recherche bool Elasticsearch avec gestion de la pertinence.
    Retourne (DataFrame résultats, hits bruts, total).
    """
    es = get_es_client()

    must, filter_, should = [], [], []

    if culture != "Toutes":
        must.append({"term": {"culture": culture}})
    if region != "Toutes":
        should.append({"term": {"region": {"value": region, "boost": 2.0}}})
    if zone != "Toutes":
        should.append({"term": {"type_zone_climatique": {"value": zone, "boost": 1.5}}})

    filter_.append({"range": {"temperature_moy_c": {"gte": temp_min, "lte": temp_max}}})
    filter_.append({"range": {"precipitation_mm":  {"lte": precip_max}}})
    filter_.append({"range": {"prix_producteur_ariary_kg": {"gte": prix_min, "lte": prix_max}}})
    if stress_min > 0:
        filter_.append({"range": {"stress_hydrique": {"gte": stress_min}}})

    # Boosts de pertinence
    should += [
        {"range": {"rendement_kg_ha":   {"gte": 1000, "boost": 1.2}}},
        {"range": {"taux_germination_pct": {"gte": 80, "boost": 1.1}}},
    ]

    resp = es.search(index=ES_INDEX, body={
        "size": nb_resultats,
        "query": {
            "bool": {
                "must":                must,
                "filter":              filter_,
                "should":              should,
                "minimum_should_match": 0,
            }
        },
        "sort": [{"_score": {"order": "desc"}}, {"date": {"order": "desc"}}],
        "_source": [
            "doc_id", "date", "region", "culture", "stade_phenologique",
            "temperature_moy_c", "precipitation_mm", "indice_secheresse",
            "prix_producteur_ariary_kg", "prix_marche_ariary_kg",
            "rendement_kg_ha", "production_tonnes",
            "stress_hydrique", "stress_thermique",
            "qualite_grain", "type_zone_climatique", "location",
        ],
    })

    hits  = resp["hits"]["hits"]
    total = resp["hits"]["total"]["value"]

    rows = []
    for h in hits:
        s = h["_source"]
        rows.append({
            "Score":               round(h["_score"], 3),
            "Date":                s.get("date", ""),
            "Région":              s.get("region", ""),
            "Culture":             s.get("culture", ""),
            "Stade":               s.get("stade_phenologique", ""),
            "Temp. (°C)":          s.get("temperature_moy_c", ""),
            "Précip. (mm)":        s.get("precipitation_mm", ""),
            "Stress hydrique":     s.get("stress_hydrique", ""),
            "Stress thermique":    s.get("stress_thermique", ""),
            "Prix prod. (Ar/kg)":  s.get("prix_producteur_ariary_kg", ""),
            "Rendement (kg/ha)":   s.get("rendement_kg_ha", ""),
            "Qualité grain":       s.get("qualite_grain", ""),
            "Zone climatique":     s.get("type_zone_climatique", ""),
        })

    return pd.DataFrame(rows), hits, total


# ═══════════════════════════════════════════════════════════════════════════════
# DONNÉES CLIMATIQUES
# ═══════════════════════════════════════════════════════════════════════════════

@st.cache_data(ttl=300)
def get_donnees_climatiques(regions: tuple, annee_debut: int, annee_fin: int):
    """
    Agrégation climatique par région et année.
    Retourne un DataFrame avec temp, précip, sécheresse, vulnérabilité.
    """
    es = get_es_client()
    resp = es.search(index=ES_INDEX, body={
        "size": 0,
        "query": {
            "bool": {"filter": [
                {"terms": {"region": list(regions)}},
                {"range": {"date": {
                    "gte": f"{annee_debut}-01-01",
                    "lte": f"{annee_fin}-12-31"
                }}}
            ]}
        },
        "aggs": {
            "par_region_annee": {
                "multi_terms": {
                    "terms": [{"field": "region"}, {"field": "annee"}]
                },
                "aggs": {
                    "temp_moy":          {"avg": {"field": "temperature_moy_c"}},
                    "temp_max":          {"max": {"field": "temperature_max_c"}},
                    "temp_min":          {"min": {"field": "temperature_min_c"}},
                    "precip_moy":        {"avg": {"field": "precipitation_mm"}},
                    "secheresse_moy":    {"avg": {"field": "indice_secheresse"}},
                    "vulnerabilite_moy": {"avg": {"field": "indice_vulnerabilite_climatique"}},
                    "humidite_moy":      {"avg": {"field": "humidite_pct"}},
                }
            }
        }
    })

    rows = []
    for b in resp["aggregations"]["par_region_annee"]["buckets"]:
        k = b["key"]
        rows.append({
            "region":        k[0],
            "annee":         k[1],
            "temp_moy":      round(b["temp_moy"]["value"] or 0, 2),
            "temp_max":      round(b["temp_max"]["value"] or 0, 2),
            "temp_min":      round(b["temp_min"]["value"] or 0, 2),
            "amplitude":     round((b["temp_max"]["value"] or 0) - (b["temp_min"]["value"] or 0), 2),
            "precip_moy":    round(b["precip_moy"]["value"] or 0, 1),
            "secheresse":    round(b["secheresse_moy"]["value"] or 0, 3),
            "vulnerabilite": round(b["vulnerabilite_moy"]["value"] or 0, 3),
            "humidite":      round(b["humidite_moy"]["value"] or 0, 1),
        })
    return pd.DataFrame(rows)


# ═══════════════════════════════════════════════════════════════════════════════
# DONNÉES AGRICOLES
# ═══════════════════════════════════════════════════════════════════════════════

@st.cache_data(ttl=300)
def get_donnees_agricoles(cultures: tuple, annee_debut: int, annee_fin: int, stade: str = "Tous"):
    """
    Agrégation agricole par culture et région.
    Retourne (df_culture, df_region).
    """
    es = get_es_client()

    filtre = [
        {"terms": {"culture": list(cultures)}},
        {"range": {"annee": {"gte": annee_debut, "lte": annee_fin}}}
    ]
    if stade != "Tous":
        filtre.append({"term": {"stade_phenologique": stade}})

    resp = es.search(index=ES_INDEX, body={
        "size": 0,
        "query": {"bool": {"filter": filtre}},
        "aggs": {
            "par_culture": {
                "terms": {"field": "culture", "size": 50},
                "aggs": {
                    "prix_prod":       {"avg": {"field": "prix_producteur_ariary_kg"}},
                    "prix_marche":     {"avg": {"field": "prix_marche_ariary_kg"}},
                    "rendement":       {"avg": {"field": "rendement_kg_ha"}},
                    "biomasse":        {"avg": {"field": "biomasse_fraiche_kg_m2"}},
                    "stress_h":        {"avg": {"field": "stress_hydrique"}},
                    "stress_t":        {"avg": {"field": "stress_thermique"}},
                    "germination":     {"avg": {"field": "taux_germination_pct"}},
                    "production":      {"sum": {"field": "production_tonnes"}},
                }
            },
            "par_region": {
                "terms": {"field": "region", "size": 50},
                "aggs": {
                    "stress_h":    {"avg": {"field": "stress_hydrique"}},
                    "stress_t":    {"avg": {"field": "stress_thermique"}},
                    "rendement":   {"avg": {"field": "rendement_kg_ha"}},
                    "prix_moy":    {"avg": {"field": "prix_producteur_ariary_kg"}},
                }
            }
        }
    })

    df_cult = pd.DataFrame([{
        "culture":         b["key"],
        "prix_prod":       round(b["prix_prod"]["value"] or 0, 0),
        "prix_marche":     round(b["prix_marche"]["value"] or 0, 0),
        "ecart_prix":      round((b["prix_marche"]["value"] or 0) - (b["prix_prod"]["value"] or 0), 0),
        "rendement":       round(b["rendement"]["value"] or 0, 1),
        "biomasse":        round(b["biomasse"]["value"] or 0, 2),
        "stress_hydrique": round(b["stress_h"]["value"] or 0, 3),
        "stress_thermique":round(b["stress_t"]["value"] or 0, 3),
        "germination":     round(b["germination"]["value"] or 0, 1),
        "production_t":    round(b["production"]["value"] or 0, 0),
    } for b in resp["aggregations"]["par_culture"]["buckets"]])

    df_reg = pd.DataFrame([{
        "region":          b["key"],
        "stress_hydrique": round(b["stress_h"]["value"] or 0, 3),
        "stress_thermique":round(b["stress_t"]["value"] or 0, 3),
        "rendement":       round(b["rendement"]["value"] or 0, 1),
        "prix_moy":        round(b["prix_moy"]["value"] or 0, 0),
    } for b in resp["aggregations"]["par_region"]["buckets"]])

    return df_cult, df_reg


# ═══════════════════════════════════════════════════════════════════════════════
# DONNÉES GÉOGRAPHIQUES (CARTE)
# ═══════════════════════════════════════════════════════════════════════════════

@st.cache_data(ttl=300)
def get_geo_data(annee: int):
    """
    Agrégation géographique par région pour la carte Folium.
    Retourne un DataFrame avec lat, lon et tous les indicateurs.
    """
    es = get_es_client()
    resp = es.search(index=ES_INDEX, body={
        "size": 0,
        "query": {"term": {"annee": annee}},
        "aggs": {
            "par_region": {
                "terms": {"field": "region", "size": 50},
                "aggs": {
                    "centroide":        {"geo_centroid": {"field": "location"}},
                    "temp_moy":         {"avg": {"field": "temperature_moy_c"}},
                    "precip_moy":       {"avg": {"field": "precipitation_mm"}},
                    "stress_hydrique":  {"avg": {"field": "stress_hydrique"}},
                    "stress_thermique": {"avg": {"field": "stress_thermique"}},
                    "vulnerabilite":    {"avg": {"field": "indice_vulnerabilite_climatique"}},
                    "secheresse":       {"avg": {"field": "indice_secheresse"}},
                    "top_culture":      {"terms": {"field": "culture", "size": 1}},
                }
            }
        }
    })

    rows = []
    for b in resp["aggregations"]["par_region"]["buckets"]:
        c = b["centroide"].get("location")
        if not c:
            continue
        top = b["top_culture"]["buckets"]
        rows.append({
            "region":          b["key"],
            "lat":             c["lat"],
            "lon":             c["lon"],
            "temp_moy":        round(b["temp_moy"]["value"] or 0, 2),
            "precip_moy":      round(b["precip_moy"]["value"] or 0, 1),
            "stress_hydrique": round(b["stress_hydrique"]["value"] or 0, 3),
            "stress_thermique":round(b["stress_thermique"]["value"] or 0, 3),
            "vulnerabilite":   round(b["vulnerabilite"]["value"] or 0, 3),
            "secheresse":      round(b["secheresse"]["value"] or 0, 3),
            "culture_dom":     top[0]["key"] if top else "N/A",
            "nb_docs":         b["doc_count"],
        })
    return pd.DataFrame(rows)
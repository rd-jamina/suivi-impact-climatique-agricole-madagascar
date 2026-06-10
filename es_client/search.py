"""
elasticsearch/search.py
------------------------
Toutes les fonctions de recherche Elasticsearch.
Importé par les pages Streamlit et les scripts de test.

Utilise .options() pour éviter le DeprecationWarning.
"""

from elasticsearch import Elasticsearch
from dotenv import load_dotenv
import os, json

load_dotenv()

ES_HOST    = os.getenv("HOSTS", "https://my-elasticsearch-project-c63487.es.us-central1.gcp.elastic.cloud:443")
ES_API_KEY = os.getenv("ES_API_KEY")
ES_INDEX   = os.getenv("ES_INDEX", "suivi_climatique")

QUERIES_DIR = os.path.join(os.path.dirname(__file__), "queries")

# ── Connexion singleton ───────────────────────────────────────────────────────
def get_es_client():
    if ES_API_KEY:
        es = Elasticsearch(ES_HOST, api_key=ES_API_KEY)
    else:
        es = Elasticsearch(ES_HOST)
    return es.options(request_timeout=60)

# ── Chargement d'un fichier query JSON ───────────────────────────────────────
def load_query(nom_fichier: str) -> dict:
    """
    Charge un fichier JSON depuis elasticsearch/queries/.
    Ex : load_query("query_multicriteres.json")
    """
    path = os.path.join(QUERIES_DIR, nom_fichier)
    with open(path, "r", encoding="utf-8") as f:
        q = json.load(f)
    q.pop("_comment", None)
    return q

# ═══════════════════════════════════════════════════════════════════════════════
# QUERY 1 — Recherche multi-critères (dynamique)
# ═══════════════════════════════════════════════════════════════════════════════
def recherche_multicritere(
    culture="Toutes",
    region="Toutes",
    zone="Toutes",
    temp_min=15.0,
    temp_max=35.0,
    precip_max=300,
    prix_min=500,
    prix_max=5000,
    stress_min=0.0,
    nb_resultats=20,
):
    """
    Recherche bool multi-critères avec gestion de pertinence.
    Les paramètres remplacent les valeurs du JSON de base.
    Retourne (hits, total).
    """
    es = get_es_client()

    must, filter_, should = [], [], []

    if culture != "Toutes":
        must.append({"term": {"culture": culture}})

    if region != "Toutes":
        should.append({"term": {"region": {"value": region, "boost": 2.0}}})

    if zone != "Toutes":
        should.append({"term": {"type_zone_climatique": {"value": zone, "boost": 1.5}}})

    filter_ += [
        {"range": {"temperature_moy_c":        {"gte": temp_min, "lte": temp_max}}},
        {"range": {"precipitation_mm":          {"lte": precip_max}}},
        {"range": {"prix_producteur_ariary_kg": {"gte": prix_min, "lte": prix_max}}},
    ]
    if stress_min > 0:
        filter_.append({"range": {"stress_hydrique": {"gte": stress_min}}})

    should += [
        {"range": {"rendement_kg_ha":      {"gte": 1000, "boost": 1.2}}},
        {"range": {"taux_germination_pct": {"gte": 80,   "boost": 1.1}}},
    ]

    query = {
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
            "rendement_kg_ha", "stress_hydrique", "stress_thermique",
            "qualite_grain", "type_zone_climatique", "location",
        ],
    }

    resp  = es.search(index=ES_INDEX, body=query)
    hits  = resp["hits"]["hits"]
    total = resp["hits"]["total"]["value"]
    return hits, total


# ═══════════════════════════════════════════════════════════════════════════════
# QUERY 2 — Zones de variation climatique (depuis JSON)
# ═══════════════════════════════════════════════════════════════════════════════
def recherche_zones_variation(
    lat=-20.0,
    lon=47.0,
    distance_km=500,
    annee_debut=2018,
    annee_fin=2024,
):
    """
    Charge query_zones_variation.json et remplace les paramètres dynamiquement.
    Retourne un DataFrame-ready list de dicts par région.
    """
    es = get_es_client()
    query = load_query("query_zones_variation.json")

    # Remplacement dynamique des paramètres
    query["query"]["bool"]["filter"][0]["geo_distance"]["distance"] = f"{distance_km}km"
    query["query"]["bool"]["filter"][0]["geo_distance"]["location"] = {"lat": lat, "lon": lon}
    query["query"]["bool"]["filter"][1]["range"]["annee"] = {"gte": annee_debut, "lte": annee_fin}

    resp = es.search(index=ES_INDEX, body=query)
    rows = []
    for b in resp["aggregations"]["par_region"]["buckets"]:
        c = b["centroide"].get("location", {})
        if not c:
            continue
        top = b["top_culture"]["buckets"]
        rows.append({
            "region":          b["key"],
            "lat":             c.get("lat", 0),
            "lon":             c.get("lon", 0),
            "temp_moy":        round(b["temp_moy"]["value"] or 0, 2),
            "temp_max":        round(b["temp_max"]["value"] or 0, 2),
            "temp_min":        round(b["temp_min"]["value"] or 0, 2),
            "precip_moy":      round(b["precip_moy"]["value"] or 0, 1),
            "secheresse":      round(b["secheresse_moy"]["value"] or 0, 3),
            "vulnerabilite":   round(b["vulnerabilite_moy"]["value"] or 0, 3),
            "culture_dom":     top[0]["key"] if top else "N/A",
            "nb_docs":         b["doc_count"],
        })
    zones_critiques = resp["aggregations"]["zones_critiques"]["doc_count"]
    return rows, zones_critiques


# ═══════════════════════════════════════════════════════════════════════════════
# QUERY 3 — Stress biométrique (depuis JSON)
# ═══════════════════════════════════════════════════════════════════════════════
def recherche_stress_biometrie(
    stress_h_min=0.6,
    stress_t_min=0.6,
    culture=None,
    region=None,
    nb_resultats=50,
):
    """
    Charge query_stress_biometrie.json et ajuste les seuils dynamiquement.
    Retourne (hits, aggs_culture, aggs_region, nb_critique).
    """
    es = get_es_client()
    query = load_query("query_stress_biometrie.json")

    # Mise à jour des seuils
    query["query"]["bool"]["filter"][0]["range"]["stress_hydrique"]["gte"]  = stress_h_min
    query["query"]["bool"]["filter"][1]["range"]["stress_thermique"]["gte"] = stress_t_min
    query["size"] = nb_resultats

    # Filtres optionnels
    if culture:
        query["query"]["bool"]["filter"].append({"term": {"culture": culture}})
    if region:
        query["query"]["bool"]["filter"].append({"term": {"region": region}})

    resp = es.search(index=ES_INDEX, body=query)

    hits        = resp["hits"]["hits"]
    agg_cult    = resp["aggregations"]["par_culture"]["buckets"]
    agg_reg     = resp["aggregations"]["par_region"]["buckets"]
    nb_critique = resp["aggregations"]["seuil_critique"]["doc_count"]

    return hits, agg_cult, agg_reg, nb_critique


# ═══════════════════════════════════════════════════════════════════════════════
# HELPERS SIMPLES (utilisés dans app.py)
# ═══════════════════════════════════════════════════════════════════════════════
def rechercher_culture(culture: str):
    es = get_es_client()
    return es.search(index=ES_INDEX, body={"query": {"term": {"culture": culture}}})

def rechercher_region(region: str):
    es = get_es_client()
    return es.search(index=ES_INDEX, body={"query": {"term": {"region": region}}})

from elasticsearch import Elasticsearch
from dotenv import load_dotenv
import os

load_dotenv()

client = Elasticsearch(
    os.getenv("HOSTS"),
    api_key=os.getenv("ES_API_KEY")
)

index_name = os.getenv("ES_INDEX")

print(client.count(index=index_name))
from elasticsearch import Elasticsearch
from dotenv import load_dotenv
import os
import json

load_dotenv()

ES_HOST = os.getenv("HOSTS", "https://my-elasticsearch-project-c63487.es.us-central1.gcp.elastic.cloud:443")
ES_API_KEY = os.getenv("ES_API_KEY")
ES_INDEX = os.getenv("ES_INDEX", "suivi_climatique")

MAPPING_PATH = os.path.join("es_client", "mapping.json")

print("── Connexion Elasticsearch ──────────────────────────────")
print(f"HOST  : {ES_HOST}")
print(f"INDEX : {ES_INDEX}")

# Connexion
if ES_API_KEY:
    es = Elasticsearch(
        ES_HOST,
        api_key=ES_API_KEY,
        verify_certs=True
    )
else:
    es = Elasticsearch(ES_HOST)

client = es.options(request_timeout=60)

# Test connexion
try:
    info = client.info()
    print(f"Connecté → Elasticsearch {info['version']['number']}")
except Exception as e:
    print(f"Erreur connexion : {e}")
    exit(1)

# Chargement mapping
print("\n── Chargement mapping ────────────────────────────────")

if not os.path.exists(MAPPING_PATH):
    print(f"Fichier introuvable : {MAPPING_PATH}")
    exit(1)

with open(MAPPING_PATH, "r", encoding="utf-8") as f:
    mapping = json.load(f)

if "mappings" not in mapping:
    print("ERREUR : mapping invalide (clé 'mappings' manquante)")
    exit(1)

print("Mapping chargé ✔")

# Reset index propre
print("\n── Reset index ────────────────────────────────────────")

if client.indices.exists(index=ES_INDEX):
    client.indices.delete(index=ES_INDEX)
    print("Ancien index supprimé")

# Création index
print("\n── Création index ──────────────────────────────────────")

client.indices.create(
    index=ES_INDEX,
    settings=mapping.get("settings", {}),
    mappings=mapping["mappings"]
)

print(f"Index '{ES_INDEX}' créé avec succès ✔")

# Vérification
info_index = client.indices.get(index=ES_INDEX)
print("Champs indexés :", len(info_index[ES_INDEX]["mappings"]["properties"]))
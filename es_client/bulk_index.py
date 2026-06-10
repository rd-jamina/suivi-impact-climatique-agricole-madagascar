from elasticsearch import Elasticsearch, helpers
from dotenv import load_dotenv
import pandas as pd
import numpy as np
import os

load_dotenv()

# =========================
# CONFIGURATION
# =========================

ES_HOST = os.getenv("HOSTS")
ES_API_KEY = os.getenv("ES_API_KEY")
ES_INDEX = os.getenv("ES_INDEX")

CSV_FILE = "data/dataset_final_merged.csv"

# =========================
# CONNEXION
# =========================

client = Elasticsearch(
    ES_HOST,
    api_key=ES_API_KEY,
    request_timeout=120
)

print("Connexion Elasticsearch :", client.ping())

# =========================
# CHARGEMENT CSV
# =========================

df = pd.read_csv(CSV_FILE)

print(f"Documents trouvés : {len(df)}")

# =========================
# NETTOYAGE
# =========================

def clean_location(value):
    try:
        if pd.isna(value):
            return None

        value = str(value).replace('"', '').replace("'", "").strip()

        lat, lon = value.split(",")

        return {
            "lat": float(lat),
            "lon": float(lon)
        }

    except:
        return None


def clean_bool(value):

    if pd.isna(value):
        return None

    value = str(value).strip().lower()

    if value in ["oui", "true", "1"]:
        return True

    if value in ["non", "false", "0"]:
        return False

    return None


# location
df["location"] = df["location"].apply(clean_location)

# bool
df["presence_marche_agricole"] = (
    df["presence_marche_agricole"]
    .apply(clean_bool)
)

# remplacer NaN
df = df.replace({np.nan: None})

# =========================
# INDEXATION
# =========================

actions = []

for _, row in df.iterrows():

    doc = row.to_dict()

    actions.append({
        "_index": ES_INDEX,
        "_id": doc["doc_id"],
        "_source": doc
    })

print("Début indexation...")

try:

    success, errors = helpers.bulk(
        client,
        actions,
        raise_on_error=False,
        chunk_size=500
    )

    print(f"Documents indexés : {success}")

    if errors:
        print(f"Erreurs : {len(errors)}")

        for err in errors[:5]:
            print(err)

except Exception as e:
    print("Erreur bulk :")
    print(e)

# =========================
# VERIFICATION
# =========================

count = client.count(index=ES_INDEX)

print("Documents dans Elasticsearch :")
print(count)
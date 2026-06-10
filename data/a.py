import pandas as pd
import numpy as np

INPUT_FILE = "data/dataset_final_merged.csv"
OUTPUT_FILE = "data/dataset_final_merged1.csv"

df = pd.read_csv(INPUT_FILE)

print("Nettoyage du dataset...")

# -----------------------------
# 1. LOCATION -> geo_point
# -----------------------------
def clean_location(value):
    try:
        if pd.isna(value):
            return None

        value = str(value).replace('"', '').replace("'", "").strip()
        lat, lon = value.split(",")

        return f"{float(lat.strip())},{float(lon.strip())}"

    except:
        return None

df["location"] = df["location"].apply(clean_location)


# -----------------------------
# 2. BOOLEAN (Oui / Non)
# -----------------------------
def clean_bool(value):
    if pd.isna(value):
        return None
    if str(value).strip().lower() == "oui":
        return True
    if str(value).strip().lower() == "non":
        return False
    return None

df["presence_marche_agricole"] = df["presence_marche_agricole"].apply(clean_bool)


# -----------------------------
# 3. NUMERIC CLEANING
# -----------------------------
numeric_cols = [
    "temperature_max_c",
    "temperature_min_c",
    "temperature_moy_c",
    "precipitation_mm",
    "humidite_pct",
    "vitesse_vent_kmh",
    "indice_secheresse",
    "hauteur_plante_cm",
    "nombre_feuilles",
    "indice_chlorophylle",
    "biomasse_fraiche_kg_m2",
    "biomasse_seche_kg_m2",
    "teneur_eau_pct",
    "densite_plants_m2",
    "taux_germination_pct",
    "taux_matiere_seche_pct",
    "superficie_ha",
    "production_tonnes",
    "rendement_kg_ha",
    "prix_producteur_ariary_kg",
    "prix_marche_ariary_kg",
    "exportation_tonnes",
    "importation_tonnes",
    "valeur_export_usd",
    "cout_intrant_ariary_ha",
    "altitude_m",
    "indice_vulnerabilite_climatique",
    "acces_irrigation_pct",
    "taux_couverture_forestiere_pct",
    "pluviometrie_annuelle_mm",
    "temperature_annuelle_moy_c"
]

for col in numeric_cols:
    df[col] = pd.to_numeric(df[col], errors="coerce")


# -----------------------------
# 4. DATE CLEAN
# -----------------------------
df["date"] = pd.to_datetime(df["date"], errors="coerce")


# -----------------------------
# 5. SUPPRESSION LIGNES INVALIDES
# -----------------------------
df = df.dropna(subset=["location", "date"])

print(f"Lignes finales : {len(df)}")

df.to_csv(OUTPUT_FILE, index=False)

print("Nettoyage terminé ✔")
print("Fichier généré :", OUTPUT_FILE)
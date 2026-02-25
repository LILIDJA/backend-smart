import os
import sys
from datetime import datetime
import psycopg2
from psycopg2.extras import execute_values
from dotenv import load_dotenv

# Charger les variables d'environnement
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    print("❌ Erreur : DATABASE_URL non définie dans .env")
    sys.exit(1)

# Connexion à PostgreSQL
conn = psycopg2.connect(DATABASE_URL)
cur = conn.cursor()
print("✅ Connecté à la base de données")

# -------------------------------------------------------------------
# 1. CRÉATION DES TABLES SI ELLES N'EXISTENT PAS
# -------------------------------------------------------------------

# Table parcelle (déjà créée par SQLAlchemy, mais on s'assure)
cur.execute("""
    CREATE TABLE IF NOT EXISTS parcelles (
        id SERIAL PRIMARY KEY,
        nom VARCHAR NOT NULL,
        proprietaire_nom VARCHAR,
        culture VARCHAR,
        superficie_ha FLOAT,
        date_creation TIMESTAMP DEFAULT NOW(),
        geometry GEOMETRY(POLYGON, 4326),
        ndvi FLOAT,
        savi FLOAT,
        ndwi FLOAT,
        humidite INTEGER,
        temperature FLOAT
    );
""")
print("✅ Table 'parcelles' vérifiée/créée")

# Table alertes
cur.execute("""
    CREATE TABLE IF NOT EXISTS alertes (
        id SERIAL PRIMARY KEY,
        parcelle_id INTEGER REFERENCES parcelles(id) ON DELETE CASCADE,
        type VARCHAR(20),
        message TEXT,
        detail TEXT,
        date TIMESTAMP DEFAULT NOW(),
        severite VARCHAR(20)
    );
""")
print("✅ Table 'alertes' vérifiée/créée")

# Table historique_ndvi
cur.execute("""
    CREATE TABLE IF NOT EXISTS historique_ndvi (
        id SERIAL PRIMARY KEY,
        parcelle_id INTEGER REFERENCES parcelles(id) ON DELETE CASCADE,
        date DATE,
        ndvi FLOAT
    );
""")
print("✅ Table 'historique_ndvi' vérifiée/créée")

conn.commit()

# -------------------------------------------------------------------
# 2. DONNÉES DES PARCELLES (extraites de ton frontend)
# -------------------------------------------------------------------
parcelles_data = [
    {
        "nom": "Parcelle 1",
        "proprietaire_nom": "Ndiaye Aliou",
        "culture": "Arachide",
        "superficie_ha": 0.8,
        "ndvi": 0.114,
        "humidite": 48,
        "temperature": 31.5,
        "geometry_points": [
            [14.048152613192855, -15.463052128271372],
            [14.048090166835404, -15.462962993883496],
            [14.047885075035897, -15.462592867625776],
            [14.048152588411439, -15.462401099620664],
            [14.048371095171802, -15.462106787550159],
            [14.048446922467594, -15.462962993883496],
            [14.048348798659644, -15.463440046665566],
            [14.048152613192855, -15.463052128271372]
        ]
    },
    {
        "nom": "Parcelle 2",
        "proprietaire_nom": "Diop Amadou",
        "culture": "Arachide",
        "superficie_ha": 1.2,
        "ndvi": 0.098,
        "humidite": 28,
        "temperature": 34.2,
        "geometry_points": [
            [14.048763521238445, -15.459600774408319],
            [14.049294119243923, -15.459961954198045],
            [14.049075681278692, -15.460925163571034],
            [14.048665443268343, -15.46125067483109],
            [14.048763521238445, -15.459600774408319]
        ]
    },
    {
        "nom": "Parcelle 3",
        "proprietaire_nom": "Sarr Modou",
        "culture": "Arachide",
        "superficie_ha": 1.5,
        "ndvi": 0.099,
        "humidite": 35,
        "temperature": 32.8,
        "geometry_points": [
            [14.050431231971316, -15.462289615008052],
            [14.05067204443857, -15.462053325082875],
            [14.051180372188357, -15.461781274688576],
            [14.051180382550319, -15.463145822240836],
            [14.05085484267146, -15.46327956868158],
            [14.050431231971316, -15.462289615008052]
        ]
    },
    {
        "nom": "Parcelle 4",
        "proprietaire_nom": "Fall Fatou",
        "culture": "Arachide",
        "superficie_ha": 1.0,
        "ndvi": 0.111,
        "humidite": 52,
        "temperature": 30.8,
        "geometry_points": [
            [14.048750174873852, -15.462530464773883],
            [14.048469177211604, -15.461718872127706],
            [14.049499255677658, -15.461183802377509],
            [14.04977124494916, -15.462325286500228],
            [14.049044439619689, -15.462615128820477],
            [14.048750174873852, -15.462530464773883]
        ]
    },
    {
        "nom": "Parcelle 5",
        "proprietaire_nom": "Gueye Oumar",
        "culture": "Arachide",
        "superficie_ha": 1.8,
        "ndvi": 0.105,
        "humidite": 42,
        "temperature": 33.5,
        "geometry_points": [
            [14.047892, -15.462845],
            [14.048156, -15.462534],
            [14.047945, -15.462198],
            [14.047623, -15.462456],
            [14.047789, -15.462789],
            [14.047892, -15.462845]
        ]
    },
    {
        "nom": "Parcelle 6",
        "proprietaire_nom": "Ba Marième",
        "culture": "Arachide",
        "superficie_ha": 1.2,
        "ndvi": 0.112,
        "humidite": 55,
        "temperature": 30.2,
        "geometry_points": [
            [14.049256, -15.460389],
            [14.049567, -15.460078],
            [14.049178, -15.459689],
            [14.048845, -15.460022],
            [14.049012, -15.460289],
            [14.049256, -15.460389]
        ]
    }
]

# Fonction pour convertir une liste de points en WKT POLYGON
def points_to_wkt(points):
    # Vérifier si le polygone est fermé (premier == dernier)
    if points[0] != points[-1]:
        points.append(points[0])  # fermer le polygone
    # Format WKT : POLYGON((lon1 lat1, lon2 lat2, ...))
    coords_str = ", ".join([f"{p[1]} {p[0]}" for p in points])  # lon lat
    return f"POLYGON(({coords_str}))"

# Insertion des parcelles
for p in parcelles_data:
    wkt_geom = points_to_wkt(p["geometry_points"])
    # Calculer SAVI et NDWI (simulation)
    # Tu peux utiliser les mêmes fonctions que dans le frontend
    ndvi = p["ndvi"]
    savi = ndvi + 0.15 * (1 - ndvi) * 0.5  # facteur L = 0.5
    ndwi = (p["humidite"] / 100) * 0.4 - 0.2 + ndvi * 0.1
    # Arrondir
    savi = round(savi, 3)
    ndwi = round(ndwi, 3)
    
    cur.execute("""
        INSERT INTO parcelles 
        (nom, proprietaire_nom, culture, superficie_ha, ndvi, savi, ndwi, humidite, temperature, geom)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, ST_GeomFromText(%s, 4326))
        RETURNING id;
    """, (
        p["nom"], p["proprietaire_nom"], p["culture"], p["superficie_ha"],
        ndvi, savi, ndwi, p["humidite"], p["temperature"],
        wkt_geom
    ))
    parcelle_id = cur.fetchone()[0]
    print(f"✅ Parcelle '{p['nom']}' insérée avec ID {parcelle_id}")

conn.commit()
print("✅ Toutes les parcelles insérées")

# -------------------------------------------------------------------
# 3. ALERTES (depuis ton frontend)
# -------------------------------------------------------------------
alertes_data = [
    {
        "parcelle_nom": "Parcelle 2",
        "type": "critique",
        "message": "Stress hydrique élevé - Parcelle 2",
        "detail": "NDWI: -0.12 • Irrigation urgente requise dans les 24h",
        "severite": "haute"
    },
    {
        "parcelle_nom": "Parcelle 5",
        "type": "warning",
        "message": "Risque d'érosion - Parcelle 5",
        "detail": "Pente: 6.2% • Aménagement anti-érosif recommandé",
        "severite": "moyenne"
    },
    {
        "parcelle_nom": "Parcelle 1",
        "type": "info",
        "message": "Correction sol nécessaire - Parcelles 1 & 3",
        "detail": "Différence NDVI/SAVI > 15% • Utiliser SAVI pour suivi",
        "severite": "basse"
    }
]

# Récupérer l'ID de chaque parcelle à partir de son nom
for a in alertes_data:
    cur.execute("SELECT id FROM parcelles WHERE nom = %s", (a["parcelle_nom"],))
    result = cur.fetchone()
    if result:
        parcelle_id = result[0]
        cur.execute("""
            INSERT INTO alertes (parcelle_id, type, message, detail, severite, date)
            VALUES (%s, %s, %s, %s, %s, NOW())
        """, (parcelle_id, a["type"], a["message"], a["detail"], a["severite"]))
        print(f"✅ Alerte pour {a['parcelle_nom']} insérée")
    else:
        print(f"⚠️ Parcelle {a['parcelle_nom']} non trouvée pour l'alerte")

conn.commit()

# -------------------------------------------------------------------
# 4. HISTORIQUE NDVI
# -------------------------------------------------------------------
historique_data = {
    "Parcelle 1": [0.108, 0.110, 0.111, 0.112, 0.113, 0.114, 0.114],
    "Parcelle 2": [0.095, 0.096, 0.097, 0.097, 0.098, 0.098, 0.098],
    "Parcelle 3": [0.096, 0.097, 0.097, 0.098, 0.098, 0.099, 0.099],
    "Parcelle 4": [0.107, 0.108, 0.109, 0.110, 0.110, 0.111, 0.111],
    "Parcelle 5": [0.102, 0.103, 0.104, 0.104, 0.105, 0.105, 0.105],
    "Parcelle 6": [0.110, 0.111, 0.111, 0.112, 0.112, 0.112, 0.112]
}
dates = ['2024-09-01', '2024-09-05', '2024-09-10', '2024-09-15', '2024-09-20', '2024-09-25', '2024-09-30']

for nom_parcelle, valeurs in historique_data.items():
    cur.execute("SELECT id FROM parcelles WHERE nom = %s", (nom_parcelle,))
    result = cur.fetchone()
    if not result:
        print(f"⚠️ Parcelle {nom_parcelle} non trouvée pour l'historique")
        continue
    parcelle_id = result[0]
    for date_str, ndvi_val in zip(dates, valeurs):
        cur.execute("""
            INSERT INTO historique_ndvi (parcelle_id, date, ndvi)
            VALUES (%s, %s, %s)
        """, (parcelle_id, date_str, ndvi_val))
    print(f"✅ Historique pour {nom_parcelle} inséré ({len(valeurs)} points)")

conn.commit()
print("✅ Historique NDVI inséré")

# -------------------------------------------------------------------
# 5. VÉRIFICATION FINALE
# -------------------------------------------------------------------
cur.execute("SELECT COUNT(*) FROM parcelles")
nb_parcelles = cur.fetchone()[0]
cur.execute("SELECT COUNT(*) FROM alertes")
nb_alertes = cur.fetchone()[0]
cur.execute("SELECT COUNT(*) FROM historique_ndvi")
nb_hist = cur.fetchone()[0]

print("\n📊 RÉCAPITULATIF :")
print(f"   - {nb_parcelles} parcelles insérées")
print(f"   - {nb_alertes} alertes insérées")
print(f"   - {nb_hist} enregistrements historiques")

cur.close()
conn.close()
print("✅ Script terminé !")
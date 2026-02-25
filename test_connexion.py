import os
from sqlalchemy import create_engine
from dotenv import load_dotenv
from urllib.parse import quote_plus

load_dotenv()

DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")

# Encoder le mot de passe pour gérer les caractères spéciaux comme @
password_encoded = quote_plus(DB_PASSWORD)
DATABASE_URL = f"postgresql://{DB_USER}:{password_encoded}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
print("URL de connexion :", DATABASE_URL)

try:
    engine = create_engine(DATABASE_URL)
    connection = engine.connect()
    print("✅ Connexion réussie à PostgreSQL !")
    connection.close()
except Exception as e:
    print("❌ Erreur de connexion :", e)
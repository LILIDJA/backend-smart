from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, Text, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from datetime import datetime, timedelta
from typing import Optional, List,Any
import bcrypt
import jwt
from pydantic import BaseModel, EmailStr, Field
import os
from dotenv import load_dotenv
import logging

# Configuration des logs
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()

# Configuration de la base de données
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://smartagroapp:Passer2026@localhost:5432/smartagromap")
SECRET_KEY = os.getenv("SECRET_KEY", "votre_secret_key_tres_securisee_2024")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Création de l'engine SQLAlchemy
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Modèles SQLAlchemy
class UserDB(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False)
    fullName = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    phone = Column(String(20), nullable=False)
    password_hash = Column(String(200), nullable=False)
    role = Column(String(20), nullable=False, default="technicien")
    cooperative = Column(String(100), default="Coopérative Agricole Barone")
    matricule = Column(String(50), unique=True)
    address = Column(String(200))
    managedParcels = Column(Integer, default=0)
    totalArea = Column(String(20), default="0 ha")
    farmersCount = Column(Integer, default=0)
    performance = Column(Float, default=0)
    lastLogin = Column(DateTime)
    isActive = Column(Boolean, default=True)
    createdAt = Column(DateTime, default=datetime.now)
    updatedAt = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # Relations
    #parcelles = relationship("ParcelleDB", back_populates="proprietaire")
    #alertes_crees = relationship("AlerteDB", foreign_keys="AlerteDB.createdBy")

class ParcelleDB(Base):
    __tablename__ = "parcelles"
    
    id = Column(Integer, primary_key=True, index=True)
    nom = Column(String(100), nullable=False)
    #proprietaire_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    #proprietaireNom = Column(String(100), nullable=False)
    culture = Column(String(50), nullable=False, default="Arachide")
    #village = Column(String(100), nullable=False, default="Barone")
    ndvi = Column(Float, nullable=False)
    savi = Column(Float)
    ndwi = Column(Float)
    humidite = Column(Float, nullable=False)
    temperature = Column(Float, nullable=False)
    superficie_ha = Column(Float, nullable=False)
    """ rendement_estime = Column(Float)
    efficience_eau = Column(Float)
    altitude = Column(Float)
    pente = Column(Float)
    exposition = Column(String(20)) """
    #geom = Column(Any, nullable=False)  # Stockage des coordonnées au format GeoJSON
    """   sante = Column(String(20), nullable=False)
    couleur = Column(String(20), default="#4CAF50")
    couleurSAVI = Column(String(20))
    couleurNDWI = Column(String(20))
    couleurMNT = Column(String(20))
    icone = Column(String(10), default="🥜")
    isActive = Column(Boolean, default=True)
    createdBy = Column(Integer, ForeignKey("users.id"), nullable=False)
    createdAt = Column(DateTime, default=datetime.now)
    updatedAt =  Column(DateTime, default=datetime.now, onupdate=datetime.now)
    """
    # Relations
    #proprietaire = relationship("UserDB", foreign_keys=[proprietaire_id], back_populates="parcelles")
    #createur = relationship("UserDB", foreign_keys=[createdBy])
    alertes = relationship("AlerteDB", back_populates="parcelle")

class AlerteDB(Base):
    __tablename__ = "alertes"
    
    id = Column(Integer, primary_key=True, index=True)
    parcelle_id = Column(Integer, ForeignKey("parcelles.id"), nullable=False)
    parcelleNom = Column(String(100), nullable=False)
    type = Column(String(20), nullable=False)  # critique, warning, info
    message = Column(String(200), nullable=False)
    detail = Column(Text, nullable=False)
    valeur = Column(Float, nullable=False)
    seuil = Column(Float, nullable=False)
    indicateur = Column(String(20), nullable=False)  # NDVI, SAVI, NDWI, etc.
    priorite = Column(Integer, default=3)  # 1-5
    statut = Column(String(20), default="active")  # active, résolue, ignorée
    traiteePar = Column(Integer, ForeignKey("users.id"))
    traiteeLe = Column(DateTime)
    commentaireTraitement = Column(Text)
    actionsRecommandees = Column(JSON)
    createdBy = Column(Integer, ForeignKey("users.id"), nullable=False)
    dateCreation = Column(DateTime, default=datetime.now)
    dateResolution = Column(DateTime)
    
    # Relations
    parcelle = relationship("ParcelleDB", back_populates="alertes")
    traiteur = relationship("UserDB", foreign_keys=[traiteePar])
    createur = relationship("UserDB", foreign_keys=[createdBy])

# Création des tables
Base.metadata.create_all(bind=engine)
logger.info("✅ Tables créées avec succès")

# Application FastAPI
app = FastAPI(title="SmartAgroMap API", version="1.0.0")

# Configuration CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8000", "http://127.0.0.1:8000", "http://localhost:5500", "http://127.0.0.1:5500"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dépendance pour obtenir la session DB
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Modèles Pydantic pour la validation
class UserCreate(BaseModel):
    username: str
    fullName: str
    email: EmailStr
    phone: str
    password: str
    role: str = "technicien"
    address: str

class UserLogin(BaseModel):
    username: str
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    fullName: str
    email: str
    phone: str
    role: str
    cooperative: str
    matricule: Optional[str]
    address: str
    managedParcels: int
    totalArea: str
    farmersCount: int
    performance: float
    lastLogin: Optional[datetime]
    
    class Config:
        from_attributes = True

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

class ParcelleCreate(BaseModel):
    nom: str
    proprietaire_id: Optional[int] = None
    proprietaireNom: Optional[str] = None
    culture: str = "Arachide"
    village: str = "Barone"
    ndvi: float
    humidite: float
    temperature: float
    superficie: str
    altitude: Optional[float] = None
    pente: Optional[float] = None
    exposition: Optional[str] = "Nord"
    geometry: List[List[float]]

class ParcelleResponse(BaseModel):
    id: int
    nom: str
    #proprietaire_id: int
    #proprietaireNom: str
    culture: str
    #village: str
    ndvi: float
    savi: Optional[float]
    ndwi: Optional[float]
    humidite: float
    #temperature: float
    superficie_ha: float
    #rendement_estime: Optional[float]
    #efficience_eau: Optional[float]
    """ altitude: Optional[float]
    pente: Optional[float]
    exposition: Optional[str] """
    #geom:str
    #sante: str
    """ couleur: str
    couleurSAVI: Optional[str]
    couleurNDWI: Optional[str]
    couleurMNT: Optional[str]
    icone: str """
    
    class Config:
        from_attributes = True

class AlerteResponse(BaseModel):
    id: int
    parcelle_id: int
    parcelleNom: str
    type: str
    message: str
    detail: str
    valeur: float
    seuil: float
    indicateur: str
    priorite: int
    statut: str
    dateCreation: datetime
    
    class Config:
        from_attributes = True

# Fonctions utilitaires
def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def calculer_indices_avances(parcelle):
    """Calcule SAVI, NDWI et détermine les couleurs"""
    
    # Calcul SAVI (simulé)
    facteurL = 0.5
    correctionSol = 0.15
    savi = parcelle.ndvi + correctionSol * (1 - parcelle.ndvi) * facteurL
    savi = min(max(savi, 0), 1)
    
    # Calcul NDWI (simulé)
    baseNDWI = (parcelle.humidite / 100) * 0.4 - 0.2
    ajustementVeg = parcelle.ndvi * 0.1
    ndwi = baseNDWI + ajustementVeg
    ndwi = min(max(ndwi, -0.5), 0.5)
    
    # Déterminer la santé
    if parcelle.ndvi >= 0.11:
        sante = "Bonne"
        couleur = "#4CAF50"
    elif parcelle.ndvi >= 0.10:
        sante = "Moyenne"
        couleur = "#FFC107"
    else:
        sante = "Critique"
        couleur = "#F44336"
    
    # Couleurs SAVI
    if savi < 0.1:
        couleurSAVI = "#D32F2F"
    elif savi < 0.3:
        couleurSAVI = "#FFC107"
    else:
        couleurSAVI = "#4CAF50"
    
    # Couleurs NDWI
    if ndwi < 0:
        couleurNDWI = "#D32F2F"
    elif ndwi < 0.2:
        couleurNDWI = "#2196F3"
    else:
        couleurNDWI = "#0D47A1"
    
    # Couleur MNT basée sur la pente
    pente = parcelle.pente or 0
    if pente < 2:
        couleurMNT = "#4CAF50"
    elif pente < 5:
        couleurMNT = "#FFC107"
    else:
        couleurMNT = "#F44336"
    
    return {
        "savi": round(savi, 3),
        "ndwi": round(ndwi, 3),
        "sante": sante,
        "couleur": couleur,
        "couleurSAVI": couleurSAVI,
        "couleurNDWI": couleurNDWI,
        "couleurMNT": couleurMNT
    }

# Routes d'authentification
@app.post("/api/auth/login", response_model=TokenResponse)
async def login(user_data: UserLogin, db: Session = Depends(get_db)):
    """Connexion utilisateur"""
    user = db.query(UserDB).filter(
        (UserDB.username == user_data.username) | (UserDB.email == user_data.username)
    ).first()
    
    if not user or not verify_password(user_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Identifiants incorrects"
        )
    
    if not user.isActive:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Compte désactivé"
        )
    
    # Mettre à jour la dernière connexion
    user.lastLogin = datetime.now()
    db.commit()
    
    # Créer le token
    access_token = create_access_token(data={"sub": str(user.id), "role": user.role})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": UserResponse.from_orm(user)
    }

@app.post("/api/auth/register", response_model=TokenResponse)
async def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """Inscription d'un nouvel utilisateur"""
    
    # Vérifier si l'utilisateur existe déjà
    existing = db.query(UserDB).filter(
        (UserDB.username == user_data.username) | (UserDB.email == user_data.email)
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Nom d'utilisateur ou email déjà utilisé"
        )
    
    # Générer le matricule
    year = datetime.now().year
    count = db.query(UserDB).count()
    role_code = {
        "admin": "AD",
        "gestionnaire": "GE",
        "technicien": "TE"
    }.get(user_data.role, "US")
    matricule = f"{role_code}-{year}-{(count + 1):03d}"
    
    # Créer l'utilisateur
    new_user = UserDB(
        username=user_data.username,
        fullName=user_data.fullName,
        email=user_data.email,
        phone=user_data.phone,
        password_hash=hash_password(user_data.password),
        role=user_data.role,
        address=user_data.address,
        matricule=matricule
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    # Créer le token
    access_token = create_access_token(data={"sub": str(new_user.id), "role": new_user.role})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": UserResponse.from_orm(new_user)
    }

# Routes pour les parcelles
@app.get("/api/parcelles", response_model=List[ParcelleResponse])
async def get_parcelles(db: Session = Depends(get_db)):
    """Récupère toutes les parcelles"""
    parcelles = db.query(ParcelleDB).all()
    return parcelles

@app.get("/api/parcelles/{parcelle_id}", response_model=ParcelleResponse)
async def get_parcelle(parcelle_id: int, db: Session = Depends(get_db)):
    """Récupère une parcelle par son ID"""
    parcelle = db.query(ParcelleDB).filter(
        ParcelleDB.id == parcelle_id,
        #ParcelleDB.isActive == True
    ).first()
    
    if not parcelle:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Parcelle non trouvée"
        )
    
    return parcelle

@app.post("/api/parcelles", response_model=ParcelleResponse)
async def create_parcelle(parcelle_data: ParcelleCreate, db: Session = Depends(get_db)):
    """Crée une nouvelle parcelle"""
    
    # Convertir la géométrie au format GeoJSON
    geometry = {
        "type": "Polygon",
        "coordinates": [parcelle_data.geometry]
    }
    
    # Calculer les indices avancés
    indices = calculer_indices_avances(parcelle_data)
    
    # Créer la parcelle
    new_parcelle = ParcelleDB(
        nom=parcelle_data.nom,
        proprietaire_id=parcelle_data.proprietaire_id or 1,  # À modifier avec l'utilisateur connecté
        proprietaireNom=parcelle_data.proprietaireNom or "Ndiaye Aliou",
        culture=parcelle_data.culture,
        village=parcelle_data.village,
        ndvi=parcelle_data.ndvi,
        savi=indices["savi"],
        ndwi=indices["ndwi"],
        humidite=parcelle_data.humidite,
        temperature=parcelle_data.temperature,
        superficie=parcelle_data.superficie,
        altitude=parcelle_data.altitude,
        pente=parcelle_data.pente,
        exposition=parcelle_data.exposition,
        geometry=geometry,
        sante=indices["sante"],
        couleur=indices["couleur"],
        couleurSAVI=indices["couleurSAVI"],
        couleurNDWI=indices["couleurNDWI"],
        couleurMNT=indices["couleurMNT"],
        rendement_estime=1.5,  # Valeur par défaut
        efficience_eau=70,      # Valeur par défaut
        createdBy=1             # À modifier avec l'utilisateur connecté
    )
    
    db.add(new_parcelle)
    db.commit()
    db.refresh(new_parcelle)
    
    # Créer les alertes automatiques
    await creer_alertes_automatiques(new_parcelle, db)
    
    return new_parcelle

# Routes pour les alertes
@app.get("/api/alertes", response_model=List[AlerteResponse])
async def get_alertes(db: Session = Depends(get_db)):
    """Récupère toutes les alertes actives"""
    alertes = db.query(AlerteDB).filter(AlerteDB.statut == "active").order_by(
        AlerteDB.priorite.desc(),
        AlerteDB.dateCreation.desc()
    ).all()
    return alertes

@app.get("/api/alertes/parcelle/{parcelle_id}", response_model=List[AlerteResponse])
async def get_alertes_parcelle(parcelle_id: int, db: Session = Depends(get_db)):
    """Récupère les alertes d'une parcelle spécifique"""
    alertes = db.query(AlerteDB).filter(
        AlerteDB.parcelle_id == parcelle_id,
        AlerteDB.statut == "active"
    ).all()
    return alertes

@app.put("/api/alertes/{alerte_id}/resoudre")
async def resoudre_alerte(alerte_id: int, db: Session = Depends(get_db)):
    """Marque une alerte comme résolue"""
    alerte = db.query(AlerteDB).filter(AlerteDB.id == alerte_id).first()
    
    if not alerte:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alerte non trouvée"
        )
    
    alerte.statut = "résolue"
    alerte.dateResolution = datetime.now()
    alerte.traiteeLe = datetime.now()
    alerte.traiteePar = 1  # À modifier avec l'utilisateur connecté
    
    db.commit()
    
    return {"message": "Alerte résolue avec succès"}

async def creer_alertes_automatiques(parcelle: ParcelleDB, db: Session):
    """Crée automatiquement des alertes basées sur les données de la parcelle"""
    alertes = []
    
    # Alerte NDVI critique
    if parcelle.ndvi < 0.10:
        alerte = AlerteDB(
            parcelle_id=parcelle.id,
            parcelleNom=parcelle.nom,
            type="critique",
            message=f"NDVI critique - {parcelle.nom}",
            detail=f"NDVI à {parcelle.ndvi} (seuil: 0.10) - Action urgente requise",
            valeur=parcelle.ndvi,
            seuil=0.10,
            indicateur="NDVI",
            priorite=5,
            createdBy=parcelle.createdBy,
            actionsRecommandees=["Irrigation urgente", "Fertilisation NPK"]
        )
        alertes.append(alerte)
    elif parcelle.ndvi < 0.11:
        alerte = AlerteDB(
            parcelle_id=parcelle.id,
            parcelleNom=parcelle.nom,
            type="warning",
            message=f"NDVI faible - {parcelle.nom}",
            detail=f"NDVI à {parcelle.ndvi} - Surveillance recommandée",
            valeur=parcelle.ndvi,
            seuil=0.11,
            indicateur="NDVI",
            priorite=3,
            createdBy=parcelle.createdBy,
            actionsRecommandees=["Surveiller humidité", "Vérifier développement"]
        )
        alertes.append(alerte)
    
    # Alerte NDWI (stress hydrique)
    if parcelle.ndwi and parcelle.ndwi < 0:
        alerte = AlerteDB(
            parcelle_id=parcelle.id,
            parcelleNom=parcelle.nom,
            type="critique",
            message=f"Stress hydrique - {parcelle.nom}",
            detail=f"NDWI négatif ({parcelle.ndwi}) - Irrigation urgente",
            valeur=parcelle.ndwi,
            seuil=0,
            indicateur="NDWI",
            priorite=5,
            createdBy=parcelle.createdBy,
            actionsRecommandees=["Irrigation immédiate", "Augmenter fréquence"]
        )
        alertes.append(alerte)
    
    # Alerte pente (risque érosion)
    if parcelle.pente and parcelle.pente > 5:
        alerte = AlerteDB(
            parcelle_id=parcelle.id,
            parcelleNom=parcelle.nom,
            type="warning",
            message=f"Risque d'érosion - {parcelle.nom}",
            detail=f"Pente de {parcelle.pente}% - Aménagements recommandés",
            valeur=parcelle.pente,
            seuil=5,
            indicateur="Pente",
            priorite=4,
            createdBy=parcelle.createdBy,
            actionsRecommandees=["Bandes enherbées", "Courbes de niveau"]
        )
        alertes.append(alerte)
    
    # Alerte humidité
    if parcelle.humidite < 30:
        alerte = AlerteDB(
            parcelle_id=parcelle.id,
            parcelleNom=parcelle.nom,
            type="critique",
            message=f"Humidité très basse - {parcelle.nom}",
            detail=f"Humidité à {parcelle.humidite}% - Irrigation urgente",
            valeur=parcelle.humidite,
            seuil=30,
            indicateur="Humidité",
            priorite=5,
            createdBy=parcelle.createdBy,
            actionsRecommandees=["Irrigation 25mm", "Paillage"]
        )
        alertes.append(alerte)
    
    # Sauvegarder les alertes
    for alerte in alertes:
        db.add(alerte)
    
    db.commit()

# Route pour initialiser les données de test
@app.post("/api/init-data")
async def init_test_data(db: Session = Depends(get_db)):
    """Initialise les données de test"""
    
    # Vérifier si des données existent déjà
    if db.query(ParcelleDB).count() > 0:
        return {"message": "Des données existent déjà"}
    
    # Créer un utilisateur de test
    admin = UserDB(
        username="admin",
        fullName="Administrateur",
        email="admin@cooperative-barone.sn",
        phone="+221 77 123 45 67",
        password_hash=hash_password("admin123"),
        role="admin",
        address="Kaffrine",
        matricule="AD-2024-001"
    )
    db.add(admin)
    db.commit()
    
    gestionnaire = UserDB(
        username="aliou.ndiaye",
        fullName="Ndiaye Aliou",
        email="aliou.ndiaye@cooperative-barone.sn",
        phone="+221 77 234 56 78",
        password_hash=hash_password("gestionnaire123"),
        role="gestionnaire",
        address="Kaffrine",
        matricule="GE-2024-001",
        managedParcels=6,
        totalArea="8.5 ha",
        farmersCount=6,
        performance=72
    )
    db.add(gestionnaire)
    db.commit()
    
    # Données des parcelles
    parcelles_data = [
        {
            "nom": "Parcelle 1",
            "proprietaire_id": gestionnaire.id,
            "proprietaireNom": "Ndiaye Aliou",
            "ndvi": 0.114,
            "humidite": 48,
            "temperature": 31.5,
            "superficie": "0.8 ha",
            "altitude": 28.5,
            "pente": 2.3,
            "exposition": "Sud",
            "geometry": [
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
            "proprietaire_id": gestionnaire.id,
            "proprietaireNom": "Diop Amadou",
            "ndvi": 0.098,
            "humidite": 28,
            "temperature": 34.2,
            "superficie": "1.2 ha",
            "altitude": 32.1,
            "pente": 1.8,
            "exposition": "Nord",
            "geometry": [
                [14.048763521238445, -15.459600774408319],
                [14.049294119243923, -15.459961954198045],
                [14.049075681278692, -15.460925163571034],
                [14.048665443268343, -15.46125067483109],
                [14.048763521238445, -15.459600774408319]
            ]
        },
        {
            "nom": "Parcelle 3",
            "proprietaire_id": gestionnaire.id,
            "proprietaireNom": "Sarr Modou",
            "ndvi": 0.099,
            "humidite": 35,
            "temperature": 32.8,
            "superficie": "1.5 ha",
            "altitude": 25.7,
            "pente": 3.2,
            "exposition": "Est",
            "geometry": [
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
            "proprietaire_id": gestionnaire.id,
            "proprietaireNom": "Fall Fatou",
            "ndvi": 0.111,
            "humidite": 52,
            "temperature": 30.8,
            "superficie": "1.0 ha",
            "altitude": 30.2,
            "pente": 2.1,
            "exposition": "Ouest",
            "geometry": [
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
            "proprietaire_id": gestionnaire.id,
            "proprietaireNom": "Gueye Oumar",
            "ndvi": 0.105,
            "humidite": 42,
            "temperature": 33.5,
            "superficie": "1.8 ha",
            "altitude": 35.8,
            "pente": 6.2,
            "exposition": "Sud",
            "geometry": [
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
            "proprietaire_id": gestionnaire.id,
            "proprietaireNom": "Ba Marième",
            "ndvi": 0.112,
            "humidite": 55,
            "temperature": 30.2,
            "superficie": "1.2 ha",
            "altitude": 27.3,
            "pente": 1.5,
            "exposition": "Nord",
            "geometry": [
                [14.049256, -15.460389],
                [14.049567, -15.460078],
                [14.049178, -15.459689],
                [14.048845, -15.460022],
                [14.049012, -15.460289],
                [14.049256, -15.460389]
            ]
        }
    ]
    
    for p_data in parcelles_data:
        geometry = {
            "type": "Polygon",
            "coordinates": [p_data.pop("geometry")]
        }
        
        indices = calculer_indices_avances(p_data)
        
        parcelle = ParcelleDB(
            **p_data,
            geometry=geometry,
            savi=indices["savi"],
            ndwi=indices["ndwi"],
            sante=indices["sante"],
            couleur=indices["couleur"],
            couleurSAVI=indices["couleurSAVI"],
            couleurNDWI=indices["couleurNDWI"],
            couleurMNT=indices["couleurMNT"],
            rendement_estime=1.5,
            efficience_eau=70,
            createdBy=gestionnaire.id
        )
        db.add(parcelle)
        db.commit()
        
        # Créer les alertes pour cette parcelle
        await creer_alertes_automatiques(parcelle, db)
    
    return {"message": "✅ Données de test initialisées avec succès"}

# Route racine
@app.get("/parcelles/geojson")
def get_parcelles_geojson(db: Session = Depends(get_db)):
    try:
        parcelles = db.query(Parcelle).all()
        
        features = []
        for p in parcelles:
            # Ignorer les parcelles sans géométrie
            if p.geometry is None:
                continue
                
            geom = geometry_to_geojson(p.geometry)
            if geom:
                feature = {
                    "type": "Feature",
                    "properties": {
                        "id": p.id,
                        "nom": p.nom,
                        #"proprietaire_nom": p.proprietaire_nom,
                        "culture": p.culture,
                        #"superficie_ha": p.superficie_ha,
                        "ndvi": p.ndvi,
                        "savi": p.savi,
                        "ndwi": p.ndwi
                    },
                    "geometry": geom
                }
                features.append(feature)
        
        # Retourner un GeoJSON valide même vide
        return {
            "type": "FeatureCollection",
            "features": features
        }
    except Exception as e:
        logger.error(f"Erreur GeoJSON: {e}")
        # Retourner un GeoJSON vide plutôt qu'une erreur 500
        return {
            "type": "FeatureCollection",
            "features": []
        }
from sqlalchemy import Column, Integer, String, Float, Date, ForeignKey, Text, DateTime
from sqlalchemy.orm import relationship
from geoalchemy2 import Geometry
from datetime import datetime
from database import Base

class Cooperative(Base):
    __tablename__ = "cooperatives"
    id = Column(Integer, primary_key=True, index=True)
    nom = Column(String(100), nullable=False)
    adresse = Column(Text)
    date_creation = Column(Date)
    users = relationship("User", back_populates="cooperative")

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    nom_complet = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    telephone = Column(String(20))
    role = Column(String(50), nullable=False)
    cooperative_id = Column(Integer, ForeignKey("cooperatives.id"))
    date_adhesion = Column(Date)
    mot_de_passe_hash = Column(String(255))
    cooperative = relationship("Cooperative", back_populates="users")

class Parcelle(Base):
    __tablename__ = "parcelles"
    id = Column(Integer, primary_key=True, index=True)
    nom = Column(String(100))
    proprietaire_nom = Column(String(100))
    cooperative_id = Column(Integer, ForeignKey("cooperatives.id"))
    culture = Column(String(50), default="Arachide")
    geom = Column(Geometry("POLYGON", srid=4326), nullable=False)
    superficie_ha = Column(Float)
    date_creation = Column(DateTime, default=datetime.now)
    #indices = relationship("IndiceHistorique", back_populates="parcelle")
    alertes = relationship("Alerte", back_populates="parcelle")

class IndiceHistorique(Base):
    __tablename__ = "indices_historiques"
    id = Column(Integer, primary_key=True, index=True)
    parcelle_id = Column(Integer, ForeignKey("parcelles.id"))
    date_mesure = Column(Date, nullable=False)
    ndvi = Column(Float)
    savi = Column(Float)
    ndwi = Column(Float)
    source = Column(String(50))
    parcelle = relationship("Parcelle", back_populates="indices")

class Alerte(Base):
    __tablename__ = "alertes"
    id = Column(Integer, primary_key=True, index=True)
    parcelle_id = Column(Integer, ForeignKey("parcelles.id"))
    type = Column(String(50), nullable=False)
    message = Column(Text)
    seuil = Column(Float)
    date_creation = Column(DateTime, default=datetime.now)
    statut = Column(String(20), default="active")
    parcelle = relationship("Parcelle", back_populates="alertes")

class Export(Base):
    __tablename__ = "exports"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    type_export = Column(String(20))
    date_export = Column(DateTime, default=datetime.now)
    fichier_url = Column(Text)
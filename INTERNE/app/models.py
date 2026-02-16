from sqlalchemy import Column, Integer, String, DateTime, Boolean
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey

Base = declarative_base()

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    organisation = Column(String, nullable=False)  # MERIZON-HAITI ou MERIZON MEDIA
    role = Column(String, nullable=False, default="membre")  # admin, staff, membre
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)
    active = Column(Boolean, default=True)

class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    message = Column(String, nullable=False)
    lien = Column(String, nullable=True)
    lu = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class Message(Base):
    __tablename__ = "messages"
    id = Column(Integer, primary_key=True, index=True)
    sender_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    content = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class Projet(Base):
    __tablename__ = "projets"
    id = Column(Integer, primary_key=True, index=True)
    nom = Column(String, nullable=False)
    description = Column(String, nullable=True)
    createur_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    date_creation = Column(DateTime, default=datetime.utcnow)

class Tache(Base):
    __tablename__ = "taches"
    id = Column(Integer, primary_key=True, index=True)
    projet_id = Column(Integer, ForeignKey("projets.id"), nullable=False)
    titre = Column(String, nullable=False)
    description = Column(String, nullable=True)
    assigne_a = Column(Integer, ForeignKey("users.id"), nullable=True)
    statut = Column(String, default="à faire")
    date_echeance = Column(DateTime, nullable=True)
    date_creation = Column(DateTime, default=datetime.utcnow)

class Fichier(Base):
    __tablename__ = "fichiers"
    id = Column(Integer, primary_key=True, index=True)
    nom_fichier = Column(String, nullable=False)
    chemin = Column(String, nullable=False)
    taille = Column(Integer, nullable=False)
    type_mime = Column(String, nullable=True)
    uploaded_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    projet_id = Column(Integer, ForeignKey("projets.id"), nullable=True)
    date_upload = Column(DateTime, default=datetime.utcnow)
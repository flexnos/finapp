from sqlalchemy import create_engine, Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SQLALCHEMY_DATABASE_URL = f"sqlite:///{os.path.join(BASE_DIR, 'finapp.db')}"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# ── Tables ──────────────────────────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id         = Column(Integer, primary_key=True, index=True)
    username   = Column(String, unique=True, index=True, nullable=False)
    email      = Column(String, unique=True, nullable=False)
    password   = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    roles      = relationship("UserRole", back_populates="user")
    documents  = relationship("Document", back_populates="uploader")


class Role(Base):
    __tablename__ = "roles"

    id          = Column(Integer, primary_key=True, index=True)
    name        = Column(String, unique=True, nullable=False)
    permissions = Column(Text, nullable=False)   # comma-separated list

    user_roles  = relationship("UserRole", back_populates="role")


class UserRole(Base):
    __tablename__ = "user_roles"

    id      = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False)

    user    = relationship("User", back_populates="roles")
    role    = relationship("Role", back_populates="user_roles")


class Document(Base):
    __tablename__ = "documents"

    id            = Column(Integer, primary_key=True, index=True)
    title         = Column(String, nullable=False)
    company_name  = Column(String, nullable=False)
    document_type = Column(String, nullable=False)   # invoice | report | contract
    file_path     = Column(String, nullable=False)
    uploaded_by   = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at    = Column(DateTime, default=datetime.utcnow)

    uploader      = relationship("User", back_populates="documents")


# ── Helpers ──────────────────────────────────────────────────────────────────

def create_tables():
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def seed_default_roles(db):
    """Insert the four default roles if they don't exist yet."""
    defaults = [
        ("admin",    "upload,edit,delete,view,manage_users,create_roles"),
        ("analyst",  "upload,edit,view,rag_search"),
        ("auditor",  "view,rag_search"),
        ("client",   "view"),
    ]
    for name, perms in defaults:
        if not db.query(Role).filter(Role.name == name).first():
            db.add(Role(name=name, permissions=perms))
    db.commit()

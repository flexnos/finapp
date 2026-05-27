from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime


# ── Auth ─────────────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    username: str
    email: EmailStr
    password: str

class LoginRequest(BaseModel):
    username: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ── Users ────────────────────────────────────────────────────────────────────

class UserOut(BaseModel):
    id: int
    username: str
    email: str
    created_at: datetime

    class Config:
        from_attributes = True


# ── Roles ────────────────────────────────────────────────────────────────────

class RoleCreate(BaseModel):
    name: str
    permissions: List[str]   # e.g. ["upload", "view", "delete"]

class RoleOut(BaseModel):
    id: int
    name: str
    permissions: str

    class Config:
        from_attributes = True

class AssignRoleRequest(BaseModel):
    user_id: int
    role_name: str


# ── Documents ────────────────────────────────────────────────────────────────

class DocumentOut(BaseModel):
    id: int
    title: str
    company_name: str
    document_type: str
    uploaded_by: int
    created_at: datetime

    class Config:
        from_attributes = True


# ── RAG ──────────────────────────────────────────────────────────────────────

class RAGSearchRequest(BaseModel):
    query: str
    top_k: Optional[int] = 5

class RAGChunk(BaseModel):
    document_id: int
    title: str
    company_name: str
    chunk_text: str
    score: float

class RAGSearchResponse(BaseModel):
    query: str
    results: List[RAGChunk]

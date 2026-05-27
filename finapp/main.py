from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from database import create_tables, seed_default_roles, SessionLocal
from routers.auth_router      import router as auth_router
from routers.documents_router import router as documents_router
from routers.rag_router       import router as rag_router
from routers.roles_router     import router as roles_router

# ── App ───────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="Financial Document Management API",
    description="""
AI-powered financial document management with semantic search.

## Features
- **Auth** — register, login, JWT tokens
- **Documents** — upload PDFs, list, search by metadata, delete
- **RAG** — index documents, semantic search, reranking
- **RBAC** — roles (Admin, Analyst, Auditor, Client) with fine-grained permissions

## Quick Start
1. `POST /auth/register` — create your account
2. Ask an admin to assign you a role via `POST /users/assign-role`
3. `POST /auth/login` → copy the `access_token`
4. Click **Authorize** (lock icon) → paste the token
5. Upload a document → index it → search!
    """,
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Startup ───────────────────────────────────────────────────────────────────

@app.on_event("startup")
def on_startup():
    create_tables()
    db: Session = SessionLocal()
    try:
        seed_default_roles(db)
    finally:
        db.close()

# ── Routers ───────────────────────────────────────────────────────────────────

app.include_router(auth_router)
app.include_router(documents_router)
app.include_router(rag_router)
app.include_router(roles_router)

# ── Health ────────────────────────────────────────────────────────────────────

@app.get("/", tags=["Health"])
def root():
    return {
        "message": "Financial Document Management API is running",
        "docs": "/docs",
        "version": "1.0.0",
    }

@app.get("/health", tags=["Health"])
def health():
    return {"status": "healthy"}

# Financial Document Management API
### Nimap AI/ML Assignment — FastAPI + RAG + RBAC

---

## What this project does

A backend API where organisations upload financial documents (invoices, reports, contracts).
Users can search them using natural language — "find documents about high debt ratio" —
powered by semantic search (RAG pipeline with reranking).

---

## Tech stack

| Layer | Tool |
|---|---|
| Web framework | FastAPI |
| Database | SQLite (via SQLAlchemy) |
| Auth | JWT (python-jose + bcrypt) |
| Embeddings | sentence-transformers `all-MiniLM-L6-v2` (free, local) |
| Vector store | ChromaDB (local, no account needed) |
| Document loading | LangChain + PyPDF |
| Reranking | cross-encoder `ms-marco-MiniLM-L-6-v2` (free, local) |

---

## Run on Google Colab (recommended)

### Cell 1 — Install packages
```python
!pip install -r /content/finapp/requirements.txt -q
```

### Cell 2 — Start the server
```python
exec(open("/content/finapp/run_colab.py").read())
```

That's it. You'll see two URLs printed — open the `/docs` URL in your browser.

---

## Run locally

```bash
pip install -r requirements.txt
uvicorn main:app --reload
# Open http://localhost:8000/docs
```

---

## API walkthrough

### 1. Register a user
```
POST /auth/register
{ "username": "alice", "email": "alice@example.com", "password": "secret123" }
```

### 2. Assign admin role (run this directly in Python once)
```python
# In a Colab cell — makes alice an admin
from database import SessionLocal, User, Role, UserRole
db = SessionLocal()
alice = db.query(User).filter(User.username == "alice").first()
admin = db.query(Role).filter(Role.name == "admin").first()
db.add(UserRole(user_id=alice.id, role_id=admin.id))
db.commit()
db.close()
print("Done!")
```

### 3. Login
```
POST /auth/login
{ "username": "alice", "password": "secret123" }
→ copy the access_token
```

### 4. Authorize in /docs
Click the lock icon (Authorize) → paste the token → click Authorize.

### 5. Upload a document
```
POST /documents/upload
Form fields: title, company_name, document_type (invoice|report|contract), file (PDF)
```

### 6. Index the document for RAG
```
POST /rag/index-document?document_id=1
```

### 7. Semantic search
```
POST /rag/search
{ "query": "financial risk related to high debt ratio", "top_k": 5 }
```

---

## All API endpoints

### Auth
| Method | Endpoint | Description |
|---|---|---|
| POST | /auth/register | Register new user |
| POST | /auth/login | Login, get JWT token |

### Documents
| Method | Endpoint | Description |
|---|---|---|
| POST | /documents/upload | Upload a PDF |
| GET | /documents | List all documents |
| GET | /documents/{id} | Get one document |
| DELETE | /documents/{id} | Delete a document |
| GET | /documents/search | Filter by metadata |

### RAG
| Method | Endpoint | Description |
|---|---|---|
| POST | /rag/index-document | Chunk + embed + store |
| DELETE | /rag/remove-document/{id} | Remove embeddings |
| POST | /rag/search | Semantic search + rerank |
| GET | /rag/context/{id} | Get document chunks |

### Roles & Permissions
| Method | Endpoint | Description |
|---|---|---|
| POST | /roles/create | Create a role (admin) |
| POST | /users/assign-role | Assign role to user |
| GET | /users/{id}/roles | List user's roles |
| GET | /users/{id}/permissions | List user's permissions |

---

## Role permissions

| Role | Permissions |
|---|---|
| admin | upload, edit, delete, view, manage_users, create_roles |
| analyst | upload, edit, view, rag_search |
| auditor | view, rag_search |
| client | view |

---

## Project structure

```
finapp/
├── main.py              # FastAPI app + startup
├── database.py          # SQLAlchemy models + DB setup
├── schemas.py           # Pydantic request/response models
├── auth.py              # JWT + password hashing + RBAC dependencies
├── rag_pipeline.py      # LangChain chunking + ChromaDB + reranking
├── run_colab.py         # One-click Colab runner with ngrok
├── requirements.txt     # All dependencies
├── routers/
│   ├── auth_router.py       # /auth/register, /auth/login
│   ├── documents_router.py  # /documents/*
│   ├── rag_router.py        # /rag/*
│   └── roles_router.py      # /roles/*, /users/*
├── uploads/             # Uploaded PDF files saved here
└── vectorstore/         # ChromaDB persisted here
```

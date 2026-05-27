from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from database import get_db, Document, User
from schemas import RAGSearchRequest, RAGSearchResponse, RAGChunk
from auth import require_permission
import rag_pipeline as rag

router = APIRouter(prefix="/rag", tags=["RAG - Semantic Search"])


@router.post("/index-document", status_code=200)
def index_document(
    document_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("upload"))
):
    """
    Generate embeddings for a document and store in the vector DB.
    Call this after uploading a document.
    """
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    n_chunks = rag.index_document(
        document_id=doc.id,
        file_path=doc.file_path,
        title=doc.title,
        company_name=doc.company_name,
    )
    return {
        "message": "Document indexed successfully",
        "document_id": document_id,
        "chunks_stored": n_chunks,
    }


@router.delete("/remove-document/{document_id}", status_code=200)
def remove_document(
    document_id: int,
    _: User = Depends(require_permission("delete"))
):
    """Remove a document's embeddings from the vector DB."""
    removed = rag.remove_document(document_id)
    if not removed:
        raise HTTPException(status_code=404, detail="No embeddings found for this document")
    return {"message": f"Embeddings for document {document_id} removed"}


@router.post("/search", response_model=RAGSearchResponse)
def semantic_search(
    payload: RAGSearchRequest,
    _: User = Depends(require_permission("rag_search"))
):
    """
    Semantic search across all indexed documents.
    Pipeline: embed query → vector search (top 20) → rerank → top 5 results.
    """
    results = rag.semantic_search(query=payload.query, top_k=payload.top_k or 5)
    chunks  = [RAGChunk(**r) for r in results]
    return RAGSearchResponse(query=payload.query, results=chunks)


@router.get("/context/{document_id}")
def get_document_context(
    document_id: int,
    _: User = Depends(require_permission("view"))
):
    """Retrieve all stored chunks for a specific document."""
    chunks = rag.get_document_context(document_id)
    if not chunks:
        raise HTTPException(status_code=404, detail="No indexed content found for this document")
    return {"document_id": document_id, "total_chunks": len(chunks), "chunks": chunks}

"""
RAG pipeline
  - Ingestion  : PDF → text → chunks → embeddings → ChromaDB
  - Retrieval  : query → embed → top-20 vector search → cross-encoder rerank → top-5
"""
import os
from typing import List

from langchain_community.document_loaders import PyPDFLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma

from sentence_transformers import CrossEncoder

BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
CHROMA_DIR  = os.path.join(BASE_DIR, "vectorstore")
EMBED_MODEL = "all-MiniLM-L6-v2"          # free, runs locally, good for semantic search
RERANK_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"  # free reranker

os.makedirs(CHROMA_DIR, exist_ok=True)

# ── Singletons (loaded once) ──────────────────────────────────────────────────

_embeddings: HuggingFaceEmbeddings = None
_vectorstore: Chroma = None
_reranker: CrossEncoder = None


def _get_embeddings() -> HuggingFaceEmbeddings:
    global _embeddings
    if _embeddings is None:
        _embeddings = HuggingFaceEmbeddings(model_name=EMBED_MODEL)
    return _embeddings


def _get_vectorstore() -> Chroma:
    global _vectorstore
    if _vectorstore is None:
        _vectorstore = Chroma(
            collection_name="financial_docs",
            embedding_function=_get_embeddings(),
            persist_directory=CHROMA_DIR,
        )
    return _vectorstore


def _get_reranker() -> CrossEncoder:
    global _reranker
    if _reranker is None:
        _reranker = CrossEncoder(RERANK_MODEL)
    return _reranker


# ── Ingestion ─────────────────────────────────────────────────────────────────

def index_document(document_id: int, file_path: str, title: str, company_name: str) -> int:
    """
    Load a PDF, split into chunks, embed, store in ChromaDB.
    Returns the number of chunks stored.
    """
    loader = PyPDFLoader(file_path)
    pages  = loader.load()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
        separators=["\n\n", "\n", ".", " ", ""],
    )
    chunks = splitter.split_documents(pages)

    if not chunks:
        return 0

    texts     = [c.page_content for c in chunks]
    metadatas = [
        {
            "document_id":  str(document_id),
            "title":        title,
            "company_name": company_name,
            "chunk_index":  str(i),
        }
        for i, _ in enumerate(chunks)
    ]
    ids = [f"doc{document_id}_chunk{i}" for i in range(len(chunks))]

    vs = _get_vectorstore()
    vs.add_texts(texts=texts, metadatas=metadatas, ids=ids)

    return len(chunks)


def remove_document(document_id: int) -> bool:
    """Remove all chunks for a document from ChromaDB."""
    vs = _get_vectorstore()
    results = vs.get(where={"document_id": str(document_id)})
    ids = results.get("ids", [])
    if ids:
        vs.delete(ids=ids)
    return bool(ids)


def get_document_context(document_id: int) -> List[dict]:
    """Return all stored chunks for a specific document."""
    vs = _get_vectorstore()
    results = vs.get(where={"document_id": str(document_id)}, include=["documents", "metadatas"])
    chunks = []
    for text, meta in zip(results.get("documents", []), results.get("metadatas", [])):
        chunks.append({"chunk_text": text, "metadata": meta})
    return chunks


# ── Retrieval + Reranking ─────────────────────────────────────────────────────

def semantic_search(query: str, top_k: int = 5) -> List[dict]:
    """
    1. Embed query
    2. Vector search → top 20 candidates
    3. Cross-encoder rerank → top_k results
    Returns list of dicts with chunk_text, document_id, title, company_name, score.
    """
    vs = _get_vectorstore()

    # Step 1 & 2 — vector search, fetch top 20
    raw = vs.similarity_search_with_score(query, k=20)
    if not raw:
        return []

    # Step 3 — rerank with cross-encoder
    reranker = _get_reranker()
    pairs    = [[query, doc.page_content] for doc, _ in raw]
    scores   = reranker.predict(pairs)

    ranked = sorted(
        zip(raw, scores),
        key=lambda x: x[1],
        reverse=True
    )[:top_k]

    results = []
    for (doc, _vec_score), rerank_score in ranked:
        meta = doc.metadata
        results.append({
            "document_id":  int(meta.get("document_id", 0)),
            "title":        meta.get("title", ""),
            "company_name": meta.get("company_name", ""),
            "chunk_text":   doc.page_content,
            "score":        round(float(rerank_score), 4),
        })

    return results

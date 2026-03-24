import faiss
import numpy as np
from sentence_transformers import SentenceTransformer
from .config import settings
from .ingestor import extract_text, chunk_text
import uuid

_model = None
_index = None
_chunks: list[dict] = []   # {doc_id, doc_name, chunk_id, text}
_docs: dict[str, dict] = {}  # doc_id -> {name, chunk_count, char_count}

def _get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(settings.EMBED_MODEL)
    return _model

def _get_index(dim: int):
    global _index
    if _index is None:
        _index = faiss.IndexFlatIP(dim)
    return _index

def ingest_document(file_bytes: bytes, filename: str) -> dict:
    text = extract_text(file_bytes, filename)
    chunks = chunk_text(text)
    model = _get_model()
    embeddings = model.encode(chunks, convert_to_numpy=True, normalize_embeddings=True)

    idx = _get_index(embeddings.shape[1])
    idx.add(embeddings)

    doc_id = str(uuid.uuid4())
    for i, (chunk, _) in enumerate(zip(chunks, embeddings)):
        _chunks.append({"doc_id": doc_id, "doc_name": filename, "chunk_id": i, "text": chunk})

    _docs[doc_id] = {"name": filename, "chunk_count": len(chunks), "char_count": len(text)}
    return {"doc_id": doc_id, "filename": filename, "chunks": len(chunks)}

def search(query: str, top_k: int = None, doc_id: str = None) -> list[dict]:
    if not _chunks or _index is None:
        return []
    top_k = top_k or settings.TOP_K
    model = _get_model()
    q_emb = model.encode([query], convert_to_numpy=True, normalize_embeddings=True)
    scores, indices = _index.search(q_emb, min(top_k * 3, len(_chunks)))

    results = []
    for score, idx in zip(scores[0], indices[0]):
        if idx < 0 or idx >= len(_chunks):
            continue
        chunk = _chunks[idx]
        if doc_id and chunk["doc_id"] != doc_id:
            continue
        results.append({**chunk, "score": float(score)})
        if len(results) >= top_k:
            break
    return results

def list_documents() -> list[dict]:
    return [{"doc_id": did, **meta} for did, meta in _docs.items()]

def get_stats() -> dict:
    return {
        "total_documents": len(_docs),
        "total_chunks": len(_chunks),
        "index_size": _index.ntotal if _index else 0,
    }

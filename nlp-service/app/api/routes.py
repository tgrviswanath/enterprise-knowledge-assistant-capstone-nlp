from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel
from ..core.knowledge_base import ingest_document, search, list_documents, get_stats
from ..core.agent import ask
from ..core.ner import extract_entities
from ..core.summarizer import summarize
from ..core.ingestor import extract_text
from ..core.session import create_session, list_sessions, get_history

router = APIRouter(prefix="/api/v1/nlp")

# --- Documents ---
@router.post("/ingest")
async def ingest(file: UploadFile = File(...)):
    try:
        content = await file.read()
        return ingest_document(content, file.filename)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/documents")
async def documents():
    return list_documents()

@router.get("/stats")
async def stats():
    return get_stats()

# --- Search ---
class SearchRequest(BaseModel):
    query: str
    top_k: int = 5
    doc_id: str | None = None

@router.post("/search")
async def search_endpoint(req: SearchRequest):
    return search(req.query, top_k=req.top_k, doc_id=req.doc_id)

# --- Q&A ---
class AskRequest(BaseModel):
    query: str
    session_id: str | None = None
    doc_id: str | None = None

@router.post("/ask")
async def ask_endpoint(req: AskRequest):
    sid = req.session_id or create_session()
    return ask(req.query, sid, doc_id=req.doc_id)

# --- Sessions ---
@router.post("/sessions")
async def new_session():
    return {"session_id": create_session()}

@router.get("/sessions")
async def sessions():
    return list_sessions()

@router.get("/sessions/{session_id}/history")
async def history(session_id: str):
    return get_history(session_id)

# --- NER ---
class NERRequest(BaseModel):
    text: str

@router.post("/ner")
async def ner(req: NERRequest):
    return extract_entities(req.text)

# --- Summarize ---
class SummarizeRequest(BaseModel):
    text: str
    num_sentences: int = 5

@router.post("/summarize")
async def summarize_endpoint(req: SummarizeRequest):
    return {"summary": summarize(req.text, req.num_sentences)}

# --- Summarize document ---
@router.post("/summarize-doc")
async def summarize_doc(file: UploadFile = File(...)):
    try:
        content = await file.read()
        text = extract_text(content, file.filename)
        return {"summary": summarize(text), "char_count": len(text)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

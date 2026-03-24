from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel
from ..core.service import call
import httpx

router = APIRouter(prefix="/api/v1")

def _handle(e):
    if isinstance(e, httpx.HTTPStatusError):
        raise HTTPException(status_code=e.response.status_code, detail=e.response.text)
    raise HTTPException(status_code=500, detail=str(e))

# --- Documents ---
@router.post("/ingest")
async def ingest(file: UploadFile = File(...)):
    try:
        content = await file.read()
        return await call("post", "/ingest", files={"file": (file.filename, content, file.content_type)})
    except Exception as e:
        _handle(e)

@router.get("/documents")
async def documents():
    try:
        return await call("get", "/documents")
    except Exception as e:
        _handle(e)

@router.get("/stats")
async def stats():
    try:
        return await call("get", "/stats")
    except Exception as e:
        _handle(e)

# --- Search ---
class SearchRequest(BaseModel):
    query: str
    top_k: int = 5
    doc_id: str | None = None

@router.post("/search")
async def search(req: SearchRequest):
    try:
        return await call("post", "/search", json=req.model_dump())
    except Exception as e:
        _handle(e)

# --- Q&A ---
class AskRequest(BaseModel):
    query: str
    session_id: str | None = None
    doc_id: str | None = None

@router.post("/ask")
async def ask(req: AskRequest):
    try:
        return await call("post", "/ask", json=req.model_dump())
    except Exception as e:
        _handle(e)

# --- Sessions ---
@router.post("/sessions")
async def new_session():
    try:
        return await call("post", "/sessions")
    except Exception as e:
        _handle(e)

@router.get("/sessions")
async def sessions():
    try:
        return await call("get", "/sessions")
    except Exception as e:
        _handle(e)

@router.get("/sessions/{session_id}/history")
async def history(session_id: str):
    try:
        return await call("get", f"/sessions/{session_id}/history")
    except Exception as e:
        _handle(e)

# --- NER ---
class NERRequest(BaseModel):
    text: str

@router.post("/ner")
async def ner(req: NERRequest):
    try:
        return await call("post", "/ner", json=req.model_dump())
    except Exception as e:
        _handle(e)

# --- Summarize ---
class SummarizeRequest(BaseModel):
    text: str
    num_sentences: int = 5

@router.post("/summarize")
async def summarize(req: SummarizeRequest):
    try:
        return await call("post", "/summarize", json=req.model_dump())
    except Exception as e:
        _handle(e)

@router.post("/summarize-doc")
async def summarize_doc(file: UploadFile = File(...)):
    try:
        content = await file.read()
        return await call("post", "/summarize-doc", files={"file": (file.filename, content, file.content_type)})
    except Exception as e:
        _handle(e)

import asyncio
from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel
from app.core.knowledge_base import ingest_document, search, list_documents, get_stats
from app.core.agent import ask
from app.core.ner import extract_entities
from app.core.summarizer import summarize
from app.core.ingestor import extract_text
from app.core.session import create_session, list_sessions, get_history

MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB

router = APIRouter(prefix="/api/v1/nlp")


@router.post("/ingest")
async def ingest(file: UploadFile = File(...)):
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty file")
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File too large. Max 20MB")
    try:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, ingest_document, content, file.filename)
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/documents")
async def documents():
    return list_documents()


@router.get("/stats")
async def stats():
    return get_stats()


class SearchRequest(BaseModel):
    query: str
    top_k: int = 5
    doc_id: str | None = None


@router.post("/search")
async def search_endpoint(req: SearchRequest):
    try:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, search, req.query, req.top_k, req.doc_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class AskRequest(BaseModel):
    query: str
    session_id: str | None = None
    doc_id: str | None = None


@router.post("/ask")
async def ask_endpoint(req: AskRequest):
    sid = req.session_id or create_session()
    try:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, ask, req.query, sid, req.doc_id)
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sessions")
async def new_session():
    return {"session_id": create_session()}


@router.get("/sessions")
async def sessions():
    return list_sessions()


@router.get("/sessions/{session_id}/history")
async def history(session_id: str):
    return get_history(session_id)


class NERRequest(BaseModel):
    text: str


@router.post("/ner")
async def ner(req: NERRequest):
    try:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, extract_entities, req.text)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class SummarizeRequest(BaseModel):
    text: str
    num_sentences: int = 5


@router.post("/summarize")
async def summarize_endpoint(req: SummarizeRequest):
    try:
        loop = asyncio.get_running_loop()
        result = await loop.run_in_executor(None, summarize, req.text, req.num_sentences)
        return {"summary": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/summarize-doc")
async def summarize_doc(file: UploadFile = File(...)):
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty file")
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File too large. Max 20MB")
    try:
        loop = asyncio.get_running_loop()
        text = await loop.run_in_executor(None, extract_text, content, file.filename)
        result = await loop.run_in_executor(None, summarize, text)
        return {"summary": result, "char_count": len(text)}
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Project 22 - Enterprise Knowledge Assistant (Capstone)

Full-stack enterprise RAG system combining every NLP technique from the 22-project roadmap:
multi-document ingestion, semantic search, RAG Q&A with memory, NER, and extractive summarization.

## Features

- **Multi-Document Knowledge Base** — Ingest PDF, DOCX, TXT into FAISS vector store
- **RAG Chat** — Multi-turn Q&A with Ollama LLM, conversation memory, source citations
- **Semantic Search** — FAISS + sentence-transformers similarity search across all docs
- **Named Entity Recognition** — spaCy extracts PERSON, ORG, GPE, DATE, MONEY, etc.
- **Extractive Summarization** — Centroid-based sentence scoring via sentence-transformers
- **Session Memory** — Per-user conversation history with turn tracking

## Architecture

```
frontend:3000 → backend:8000 → nlp-service:8001
                                    ↓
                    FAISS + sentence-transformers + spaCy + Ollama
```

## Quick Start

```bash
# nlp-service
cd nlp-service && python -m venv venv && venv\Scripts\activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
uvicorn app.main:app --port 8001 --reload

# backend
cd backend && python -m venv venv && venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --port 8000 --reload

# frontend
cd frontend && npm install && npm start

# Optional: Ollama for LLM answers
ollama pull llama3
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/ingest` | Upload document to knowledge base |
| GET | `/api/v1/documents` | List all documents |
| GET | `/api/v1/stats` | Knowledge base stats |
| POST | `/api/v1/search` | Semantic search |
| POST | `/api/v1/ask` | RAG Q&A with session memory |
| POST | `/api/v1/sessions` | Create new session |
| GET | `/api/v1/sessions` | List all sessions |
| GET | `/api/v1/sessions/{id}/history` | Get conversation history |
| POST | `/api/v1/ner` | Named entity extraction |
| POST | `/api/v1/summarize` | Summarize text |
| POST | `/api/v1/summarize-doc` | Upload & summarize document |

## Tech Stack

- **NLP**: spaCy, sentence-transformers, FAISS, Ollama (llama3)
- **Parsing**: PyMuPDF, python-docx
- **Backend**: FastAPI + httpx
- **Frontend**: React 18 + MUI + Recharts

## NLP Techniques Used (Capstone Summary)

| Technique | Module |
|-----------|--------|
| Document chunking | `ingestor.py` |
| Dense retrieval | `knowledge_base.py` (FAISS) |
| RAG pipeline | `agent.py` (Ollama) |
| Conversation memory | `session.py` |
| Named Entity Recognition | `ner.py` (spaCy) |
| Extractive summarization | `summarizer.py` |
